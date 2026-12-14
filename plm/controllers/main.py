# -*- coding: utf-8 -*-

import functools
import base64
import json
import logging
import os
import copy
from odoo import _
from odoo.exceptions import AccessError
from odoo.http import Controller, route, request, Response
from odoo.http.session import authenticate, save_session
from odoo.tools.misc import DEFAULT_SERVER_DATETIME_FORMAT
from werkzeug.exceptions import HTTPException


def _plm_document(doc_id):
    """The PLM document with that id, as the user, or an empty recordset.

    These are the CAD client's routes: they read and write the file, the
    preview and the printout of a PLM document. Browsing whatever id was given
    let them write on any attachment the user may write -- the one of an
    invoice, say. The write access itself has always been checked by the ORM.

    An id taken from the url is a string, and it must be searched as an
    integer: since odoo/odoo#303349 the search of ir.attachment checks the
    domain again in Python, where '12' is not 12 and no document is found.
    """
    try:
        doc_id = int(doc_id)
    except (TypeError, ValueError):
        return request.env["ir.attachment"]
    return request.env["ir.attachment"].search(
        [("id", "=", doc_id), ("is_plm", "=", True)], limit=1
    )


def _readable(record):
    """The record when the user may read it, an empty recordset otherwise.

    These routes are auth="user", so anybody with an Odoo account reaches them,
    and they used to answer under sudo: the previews, images and printouts of
    every document and component of every company were served by id. What a
    user may see here is what the access rights, the PLM levels and the
    plm.access nodes allow. A record that may not be read answers as a missing
    one, so the routes cannot be walked by id either.
    """
    if not record.exists() or not record.has_access("read"):
        return record.browse()
    return record


def webservice(f):
    @functools.wraps(f)
    def wrap(*args, **kw):
        try:
            return f(*args, **kw)
        except HTTPException:
            raise
        except Exception as e:
            logging.error(e)
            return Response(response=f"{e}", status=500)

    return wrap


# The relations /plm_document_upload/extra_file makes between a document and a
# file beside it: the first is the default, Web3DTree the 3D viewer's.
EXTRA_FILE_LINK_KINDS = ("ExtraTree", "Web3DTree")

# The magic bytes of the formats a preview can be stored in.
IMAGE_SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"BM", "image/bmp"),
)


def image_response(image):
    """Serve a stored image with its real content type.

    Returning the bytes alone leaves Odoo's default text/html on the response,
    and since it also sends X-Content-Type-Options: nosniff the browser is told
    not to guess: the image is fetched but never drawn, so previews come out
    blank. Up to 15.0 the same code worked only because that release did not
    send nosniff.
    """
    if not image:
        raise request.not_found()
    payload = bytes(image)
    mimetype = "application/octet-stream"
    for signature, candidate in IMAGE_SIGNATURES:
        if payload.startswith(signature):
            mimetype = candidate
            break
    return request.make_response(
        payload,
        headers=[
            ("Content-Type", mimetype),
            ("Content-Length", str(len(payload))),
        ],
    )


class UploadDocument(Controller):

    @route(
        "/plm_document_upload/isalive",
        type="http",
        auth="none",
        methods=["GET"],
        csrf=False,
    )
    @webservice
    def isalive(self):
        return Response("True", status=200)

    @route(
        "/plm_document_upload/login",
        type="http",
        auth="none",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def login(self, login, password, db=None):
        if db and db != request.db:
            raise Exception(_("Could not select database '%s'") % db)
        credential = {"type": "password", "login": login, "password": password}
        # Odoo 20 moved authenticate from the session to odoo.http.session,
        # and the session is saved explicitly, as /web/session/authenticate does
        uid = authenticate(request.session, request.env, credential).get("uid")
        if not uid:
            return Response(response="Wrong login/password", status=401)
        save_session(request, request.env)
        return Response(
            headers={
                "X-CSRF-TOKEN": request.csrf_token(),
            }
        )

    @route(
        "/plm_document_upload/upload_pdf",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def upload_pdf(self, file_stream=None, doc_id=False, **kw):
        logging.info("start upload PDF %r" % (doc_id))
        if doc_id:
            logging.info("start json %r" % (doc_id))
            doc_id = json.loads(doc_id)
            logging.info("start write %r" % (doc_id))
            value1 = file_stream.stream.read()
            ir_attachment_id = _plm_document(doc_id)
            if not ir_attachment_id:
                logging.info("no plm document %r" % (doc_id))
                return Response("Failed upload", status=400)
            ir_attachment_id.write(
                {
                    "printout": base64.b64encode(value1).decode(),
                }
            )
            logging.info("upload %r" % (doc_id))
            return Response("Upload succeeded", status=200)
        logging.info("no upload %r" % (doc_id))
        return Response("Failed upload", status=400)

    @route(
        "/plm_document_upload/upload",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def upload(self, mod_file=None, doc_id=False, filename="", **kw):
        logging.info("start upload %r" % (doc_id))
        if doc_id:
            logging.info("start json %r" % (doc_id))
            doc_id = json.loads(doc_id)
            logging.info("start write %r" % (doc_id))
            value1 = mod_file.stream.read()
            to_write = {"raw": base64.b64encode(value1).decode(), "name": filename}
            preview = kw.get("preview", "")
            if preview:
                to_write["preview"] = base64.b64encode(preview.stream.read()).decode()
            ir_attachment_id = _plm_document(doc_id)
            if not ir_attachment_id:
                logging.info("no plm document %r" % (doc_id))
                return Response("Failed upload", status=400)
            ir_attachment_id.write(to_write)
            ir_attachment_id.sudo().update_component_preview()
            ir_attachment_id.setupCadOpen(hostname=kw.get('hostname', ''),
                                          pws_path=kw.get('hostpws', ''),
                                          operation_type='save',
                                          dbthread=kw.get('dbThread', ''))

            logging.info("upload %r" % (doc_id))
            return Response("Upload succeeded", status=200)
        logging.info("no upload %r" % (doc_id))
        return Response("Failed upload", status=400)

    @route('/plm/download_structure',
           type='http',
           auth='user',
           methods=['GET'])
    def plm_download_structure(self,
                               attachment_id,
                               hostname,
                               hostpws,
                               mode='active',*k,**Kw):
        """
        get all the data from the document in order to be able to understed how to download it
        :attachment_id int ir_attachment id
        :hostname host name where the request came
        :hostpws host pws where tehe request came
        :mode if latest value is passed get the latest version
                get all the data from the document in order to be able to understed how to download it
        :return: (
                    <attachmen_id used for download>,
                    [{  name: '',
                     ent_id: Int,
                     engineering_code: str,
                     engineering_revison: Int,
                     flags:{in:True/False
                           out:True/False
                           out_user:{'name': '',
                                     'machine': '',
                                     'pws_path':''
                                    }
                           }
                    'related_products': []
                    'last_update': datetime
                    'last_my_open': datetime
                    'is_downloadable': Boolean
                    'is_last_revision':Boolean
                     }
                 ] )
        """
        latest=False
        if mode=='latest':
            latest=True
        if not request.env.user.has_group("plm.group_plm_view_user"):
            return Response(mimetype="text/plain",
                            status=403,
                            response=f"No permissions to download {attachment_id}")
        # As the user, not sudo: the access rights, the PLM levels and the
        # plm.access node decide. A document the user may not read is not found,
        # the same answer an unknown id gets, and the structure it builds is
        # read the same way, so a child nobody may see does not travel either.
        for ir_attachment_id in _plm_document(attachment_id):
            try:
                return Response(json.dumps(ir_attachment_id.download_structure(hostname,
                                                                               hostpws,
                                                                               latest)))
            except AccessError as ex:
                # A child of the structure the user may not read.
                logging.warning(ex)
                return Response(mimetype="text/plain",
                                status=403,
                                response=_("You are not allowed to read a document in the structure of %(name)s.",
                                           name=ir_attachment_id.name))
            except Exception as ex:
                logging.error(ex)
                raise ex
        return Response(mimetype="text/plain",
                        status=404,
                        response=_("Document %(id)s not found, or you are not allowed to read it.",
                                   id=attachment_id))

    @route('/plm/download',
           type='http',
           auth='user',
           methods=['GET'])
    @webservice
    def plm_download(self,
                     attachment_id):
        """
        downlaod an odoo attachemnt
        :attachemnt_id internal odoo id for the given attachment
        :return: file request
        """
        if not request.env.user.has_group("plm.group_plm_view_user"):
            return Response(mimetype="text/plain",
                            status=403,
                            response=f"No permissions to download {attachment_id}")
        # As the user: see plm_download_structure above.
        for ir_attachment_id in _plm_document(attachment_id):
            return request.env['ir.binary']._get_stream_from(ir_attachment_id,
                                                             field_name='raw').get_response()
        return Response(mimetype="text/plain",
                        status=404,
                        response=_("Document %(id)s not found, or you are not allowed to read it.",
                                   id=attachment_id))

    @route("/plm_document_upload/download", type="http", auth="user", methods=["GET"])
    @webservice
    def download(self, requestvals="[[],[],-1]", **kw):
        logging.info("Download with arguments %r kw %r" % (requestvals, kw))
        if not requestvals:
            logging.info("No file requests to download")
            return Response([], status=200)
        requestvals = json.loads(requestvals)
        ir_attachment = request.env["ir.attachment"]
        result = ir_attachment.GetSomeFiles(requestvals)
        docContent = ""
        result2 = {}
        for docTuple in result:
            docId, docName, docContent, checkOutByMe, timeDoc = docTuple
            if not docContent:
                docContent = ""
                docTuple = (docId, docName, docContent, checkOutByMe, timeDoc)
            result2 = copy.deepcopy(list(docTuple))
            docContent = result2[2]
            result2[2] = ""
            break
        return Response(docContent, headers={"result": [result2]})

    @route(
        "/plm_document_upload/upload_preview",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def upload_preview(self, mod_file=None, doc_id=False, **kw):
        logging.info("start upload preview %r" % (doc_id))
        if doc_id:
            logging.info("start json %r" % (doc_id))
            doc_id = json.loads(doc_id)
            logging.info("start write %r" % (doc_id))
            value1 = mod_file.stream.read()
            request.env["ir.attachment"].browse(doc_id).write(
                {
                    "preview": base64.b64encode(value1).decode(),
                }
            )
            logging.info("upload %r" % (doc_id))
            return Response("Upload succeeded", status=200)
        logging.info("no upload %r" % (doc_id))
        return Response("Failed upload", status=400)

    @route(
        "/plm_document_upload/zip_archive",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def upload_zip(self, attachment_id=None, filename="", **kw):
        logging.info("start upload zip %r" % (attachment_id))
        if attachment_id:
            attachment_id = json.loads(attachment_id)
            value1 = kw.get("file_stream").stream.read()
            from_ir_attachment_id = request.env["ir.attachment"].browse(attachment_id)
            zip_name, _zipExtention = os.path.splitext(filename)
            zip_ir_attachment_id = request.env["ir.attachment"].search(
                [
                    ("engineering_code", "in", [zip_name, filename]),
                    (
                        "engineering_revision",
                        "=",
                        from_ir_attachment_id.engineering_revision,
                    ),
                    ("document_type", "=", "other"),
                    ("name", "=", filename),
                ]
            )
            to_write = {
                "raw": base64.b64encode(value1).decode(),
                "name": filename,
                "engineering_code": zip_name,
                "engineering_revision": from_ir_attachment_id.engineering_revision,
            }
            link_id = request.env["ir.attachment.relation"]
            new_context = request.env.context.copy()
            new_context["backup"] = False
            new_context["check"] = (
                False  # Or zip file will not be updated if in check-in
            )
            contex_brw = request.env["ir.attachment"].with_context(new_context)
            to_write["is_plm"] = True
            if not zip_ir_attachment_id:
                if from_ir_attachment_id.engineering_code == zip_name:
                    to_write['engineering_code'] = filename
                # The extra file lives where the document it belongs to lives.
                to_write['res_model'] = 'plm.access'
                to_write['res_id'] = (
                    from_ir_attachment_id.plm_access_id
                    or contex_brw._get_plm_access_for(to_write['engineering_code'])
                ).id
                zip_ir_attachment_id  = contex_brw.create(to_write)
            else:
                del to_write["name"]
                del to_write["engineering_code"]
                del to_write["engineering_revision"]
                zip_ir_attachment_id.with_context(new_context).write(to_write)
                link_id = link_id.search(
                    [
                        ("parent_id", "=", from_ir_attachment_id.id),
                        ("child_id", "=", zip_ir_attachment_id.id),
                        ("link_kind", "=", "PkgTree"),
                    ]
                )
            if not link_id:
                request.env["ir.attachment.relation"].create(
                    {
                        "parent_id": from_ir_attachment_id.id,
                        "child_id": zip_ir_attachment_id.id,
                        "link_kind": "PkgTree",
                    }
                )
            return Response("Zip Upload succeeded", status=200)
        logging.info("Zip no upload %r" % (attachment_id))
        return Response("Zip Failed upload", status=400)

    @route(
        "/plm_document_upload/get_zip_archive",
        type="http",
        auth="user",
        methods=["get"],
        csrf=False,
    )
    @webservice
    def download_zip(self, ir_attachment_id=None, **kw):
        ir_attachment_id = json.loads(ir_attachment_id)
        attachment = request.env["ir.attachment"]
        pkg_ids = attachment.getRelatedPkgTree(ir_attachment_id)
        for pkg_id in pkg_ids:
            pkg_brws = attachment.browse(pkg_id)
            return Response(base64.b64encode(bytes(pkg_brws.raw)), headers={"file_name": pkg_brws.name})
        return Response(status=200)

    @route(
        "/plm_document_upload/get_files_write_time",
        type="http",
        auth="user",
        methods=["get"],
        csrf=False,
    )
    @webservice
    def get_files_write_time(self, ir_attachment_ids=None, **kw):
        ir_attachment_ids = json.loads(ir_attachment_ids)
        attachment = request.env["ir.attachment"]
        out = []
        for attachment_id in attachment.search([("id", "in", ir_attachment_ids)]):
            if attachment_id._is_checkedout_for_me():
                out.append(
                    (
                        attachment_id.id,
                        attachment_id.name,
                        attachment_id.write_date.strftime(
                            DEFAULT_SERVER_DATETIME_FORMAT
                        ),
                    )
                )
        try:
            out = json.dumps(out)
        except Exception as ex:
            logging.error(f"Error dumps object {out}")
            out = json.dumps([])
        return Response(out)

    @route(
        "/plm_document_upload/extra_file",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,
    )
    @webservice
    def upload_extra_file(
        self,
        product_id="",
        doc_name="",
        doc_rev="0",
        related_attachment_id="",
        link_kind=EXTRA_FILE_LINK_KINDS[0],
        related_engineering_code="",
        related_engineering_revision="",
        **kw
    ):
        """A file the CAD client writes beside a document at its check-in.

        It is the document's child with link_kind, ExtraTree by default or
        Web3DTree for its 3D web file (a .glb of OmniaGLTFConverter); the
        document is related_attachment_id, else the one with
        related_engineering_code and related_engineering_revision (the part
        files of an assembly, which the client knows by code). Without a
        document the file only goes to the product."""
        logging.info("Start upload extra file %r" % (product_id))
        #
        try:
            product_id = int(product_id)
        except Exception:
            product_id = 0
        try:
            doc_rev = int(doc_rev)
        except Exception:
            doc_rev = 0
        try:
            related_attachment_id = int(related_attachment_id)
        except Exception:
            related_attachment_id = 0
        if link_kind not in EXTRA_FILE_LINK_KINDS:
            # HiTree and the others drive the check-out and the download
            logging.warning(
                "Extra file %r refused: link kind %r" % (doc_name, link_kind)
            )
            return Response(
                "Extra file Failed upload: link kind %s" % link_kind, status=400
            )
        if not related_attachment_id and related_engineering_code:
            try:
                related_revision = int(related_engineering_revision)
            except Exception:
                related_revision = 0
            related = request.env["ir.attachment"].search(
                [
                    ("engineering_code", "=", related_engineering_code),
                    ("engineering_revision", "=", related_revision),
                    ("is_plm", "=", True),
                ],
                limit=1,
            )
            if not related:
                logging.warning(
                    "Extra file %r refused: no document %r revision %r"
                    % (doc_name, related_engineering_code, related_revision)
                )
                return Response(
                    "Extra file Failed upload: no such document", status=400
                )
            related_attachment_id = related.id
        #
        if doc_name:
            value1 = kw.get("file_stream").stream.read()
            ir_attachment_id = request.env["ir.attachment"].search(
                [
                    ("engineering_code", "=", doc_name),
                    ("engineering_revision", "=", doc_rev),
                ]
            )
            to_write = {
                "raw": base64.b64encode(value1).decode(),
                "name": kw.get("filename") or doc_name,
                "engineering_code": doc_name,
                "engineering_revision": doc_rev,
            }
            new_context = request.env.context.copy()
            new_context["backup"] = False
            new_context["check"] = (
                False  # Or zip file will not be updated if in check-in
            )
            contex_brw = request.env["ir.attachment"].with_context(new_context)
            to_write["is_plm"] = True
            if not ir_attachment_id:
                to_write['res_model'] = 'plm.access'
                to_write['res_id'] = contex_brw._get_plm_access_for(doc_name).id
                ir_attachment_id = contex_brw.create(to_write)
            else:
                ir_attachment_id.with_context(new_context).write(to_write)
            if related_attachment_id:
                request.env["ir.attachment.relation"].saveDocumentRelationNew(
                    related_attachment_id, ir_attachment_id.id, link_kind=link_kind
                )
                related = request.env["ir.attachment"].browse(related_attachment_id)
                if link_kind == "Web3DTree" and "has_web3d" in related._fields:
                    # stored, and computed from the name only: the Web3DTree
                    # relation just created does not trigger it
                    request.env.add_to_compute(related._fields["has_web3d"], related)
            if product_id:
                product_id = request.env["product.product"].browse(product_id)
                request.env["plm.component.document.rel"].createFromIds(
                    product_id, ir_attachment_id
                )
            else:
                if related_attachment_id:
                    for product_id in (
                        request.env["ir.attachment"]
                        .browse(related_attachment_id)
                        .linkedcomponents
                    ):
                        request.env["plm.component.document.rel"].createFromIds(
                            product_id, ir_attachment_id
                        )
                        break
            return Response("Extra file Upload succeeded", status=200)
        logging.info("Extra file no upload %r" % (ir_attachment_id))
        return Response("Extra file Failed upload", status=400)

    @route(
        "/plm/ir_attachment_preview/<int:id>",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False,
    )
    @webservice
    def get_preview(self, id):
        attachment = _readable(request.env["ir.attachment"].browse(id))
        if not attachment:
            raise request.not_found()
        return image_response(attachment.preview)

    @route(
        "/plm/product_product_image_1920/<int:id>",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False,
    )
    @webservice
    def get_product_preview(self, id):
        product = _readable(request.env["product.product"].browse(id))
        if not product:
            raise request.not_found()
        return image_response(product.image_1920)

    @route(
        "/plm/product_product_preview/<int:product_id>",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False,
    )
    @webservice
    def get_pp_preview(self, product_id):
        product = _readable(request.env["product.product"].browse(product_id))
        if not product:
            raise request.not_found()
        return image_response(product.image_1920)

    @route(
        "/plm/ir_attachment_printout/<int:id>",
        type="http",
        auth="user",
        methods=["GET"],
        csrf=False,
    )
    @webservice
    def get_printout(self, id):
        try:
            for ir_attachement_id in _readable(request.env["ir.attachment"].browse(id)):
                if ir_attachement_id.printout:
                    print_out_data = request.env[
                        "report.plm.ir_attachment_pdf"
                    ]._render_qweb_pdf(ir_attachement_id)
                    print_out_data = print_out_data[0]
                    if print_out_data:
                        headers = [
                            ("Content-Type", "application/pdf"),
                            ("Content-Length", len(print_out_data)),
                            (
                                "Content-Disposition",
                                f'inline; filename="{ir_attachement_id.engineering_code}_{ir_attachement_id.engineering_revision}.pdf"',
                            ),
                        ]
                        return request.make_response(print_out_data, headers)
                    else:
                        raise request.not_found(
                            f"Pdf document {ir_attachement_id.engineering_code} not Available"
                        )
                else:
                    raise request.not_found(
                        f"Pdf document {ir_attachement_id.engineering_code} not Available"
                    )
            # The document does not exist, or the user may not read it: the two
            # answer the same, so the route cannot be walked by id.
            raise request.not_found()
        except HTTPException:
            raise
        except Exception as ex:
            return Response(f"{ex}", status=500)
