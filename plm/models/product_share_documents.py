##############################################################################
#
#    OmniaSolutions, Your own solutions
#    Copyright (C) 2010 OmniaSolutions (<https://www.omniasolutions.website>). All Rights Reserved
#    $Id$
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
"""Documents of a product shared outside engineering (sales, purchases).

The widget PlmShareProductImage shows, next to the image of a product, one
button per kind of document: here the PDF of the drawings; other modules add
their kinds (plm_web_3d adds the 3D web models). The native CAD files are
never listed nor opened from there.
"""
from urllib.parse import urlsplit

from odoo import _, fields, models
from odoo.exceptions import UserError


def _image_unique(record):
    """The write date of the record when it has an image, False otherwise."""
    if record.with_context(bin_size=True).image_128:
        return fields.Datetime.to_string(record.write_date)
    return False


def relative_url(url):
    """The url without its host, so it opens on the server the user is on."""
    parts = urlsplit(url)
    return parts.path + ("?" + parts.query if parts.query else "")


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_share_documents(self):
        """The documents that may be shared, by kind: {kind: ir.attachment}.
        A module adds its kind by extending this method."""
        self.ensure_one()
        return {
            # the documents with a printout (the PDF of a drawing)
            "pdf": self.linkeddocuments.with_context(bin_size=True).filtered("printout"),
        }

    def _plm_share_document_name(self, kind, document):
        if kind == "pdf":
            return document.printout_name or document.name
        return document.name

    def _plm_share_document_action(self, kind, document):
        """The action that opens the document of that kind."""
        if kind == "pdf":
            return {
                "type": "ir.actions.act_url",
                "url": relative_url(document.getPrintoutUrl()),
                "target": "new",
            }
        raise UserError(_("This document cannot be opened from here."))

    def get_plm_share_documents(self):
        """What the widget shows for the product: {"unique": the image
        version, <kind>: [{"id", "name"}]}, by id and name only."""
        self.ensure_one()
        # sudo: only names are sent, the files are opened by the action below
        return self._plm_share_info(self.sudo()._plm_share_documents())

    def _plm_share_info(self, documents_by_kind):
        """What the widget shows for the given documents ({kind: ir.attachment}):
        {"unique": the image version, <kind>: [{"id", "name"}]}."""
        self.ensure_one()
        product = self.sudo()
        result = {"unique": _image_unique(self)}
        for kind, documents in documents_by_kind.items():
            result[kind] = [
                {"id": document.id, "name": product._plm_share_document_name(kind, document)}
                for document in documents
            ]
        return result

    def action_plm_share_open(self, kind, document_id):
        """Open a document listed by get_plm_share_documents, and only those."""
        self.ensure_one()
        return self._plm_share_open(self.sudo()._plm_share_documents(), kind, document_id)

    def _plm_share_open(self, documents_by_kind, kind, document_id):
        """Open a document of the given ones ({kind: ir.attachment}), and only those."""
        self.ensure_one()
        documents = documents_by_kind.get(kind)
        document = documents and documents.filtered(lambda doc: doc.id == document_id)
        if not document:
            raise UserError(_("This document is not available for this product."))
        return self.sudo()._plm_share_document_action(kind, document)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # the documents are linked to the variant (linkeddocuments of the template
    # is related to product_variant_id); the image is the template's own

    def get_plm_share_documents(self):
        self.ensure_one()
        result = {}
        if self.product_variant_id:
            result = self.product_variant_id.get_plm_share_documents()
        result["unique"] = _image_unique(self)
        return result

    def action_plm_share_open(self, kind, document_id):
        self.ensure_one()
        if not self.product_variant_id:
            raise UserError(_("This document is not available for this product."))
        return self.product_variant_id.action_plm_share_open(kind, document_id)
