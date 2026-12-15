import io
import zipfile

from odoo import http
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.exceptions import AccessError, MissingError
from odoo.http import request

from odoo.addons.plm.report.book_collector import isPdf

# the report of the drawings a product gives on the portal
PORTAL_REPORT = "report.plm.product_production_pdf_latest"


def portal_drawings(product):
    """The drawings of the product the portal gives: the documents the portal
    report prints, released or under modify, with a PDF to print."""
    # bin_size: only whether the printout exists is read, not its content
    product = product.sudo().with_context(bin_size=True)
    return [
        document
        for _product, document in product.env[PORTAL_REPORT].getDocument(product, True)
        if (document.printout and document.printout != "None") or isPdf(document.name)
    ]


class PortalPurchaseDownload(CustomerPortal):

    @http.route(
        "/my/purchase/<int:order_id>/download_docs",
        type="http",
        auth="user",
        website=True,
    )
    def download_purchase_documents(self, order_id, access_token=None, **kwargs):
        # Enforce that the caller may actually see this order: portal record
        # rules for a logged-in owner, or a valid share access_token. Raises
        # AccessError/MissingError otherwise — never sudo-browse a raw id.
        try:
            order = self._document_check_access(
                "purchase.order", order_id, access_token
            )
        except (AccessError, MissingError):
            return request.redirect("/my")

        zip_buffer = io.BytesIO()
        zip_file = zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED)
        report = request.env[PORTAL_REPORT]
        written = 0
        # a product on several lines gets one file
        for product in order.order_line.product_id:
            if not portal_drawings(product):
                # no released drawing: no file, never an empty PDF
                continue
            # the same rendering as the report the line downloads
            pdf_content = report._render_qweb_pdf(product.sudo(), -1, True)
            filename = f"{product.display_name.replace('/', '_')}.pdf"
            zip_file.writestr(filename, pdf_content)
            written += 1
        zip_file.close()
        if not written:
            # back to the order, which tells there is nothing to download
            return request.redirect(
                order.get_portal_url(query_string="&plm_download=no_drawings")
            )
        zip_buffer.seek(0)

        zip_filename = f"PO_{order.name}_Documents.zip"
        return request.make_response(
            zip_buffer.getvalue(),
            headers=[
                ("Content-Type", "application/zip"),
                ("Content-Disposition", f'attachment; filename="{zip_filename}"'),
            ],
        )
