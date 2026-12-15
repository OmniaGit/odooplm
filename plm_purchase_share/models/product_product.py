from odoo import models

from odoo.addons.plm.report.book_collector import isPdf

# the report of the drawings a product gives on the portal
PORTAL_REPORT = "report.plm.product_production_pdf_latest"


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_portal_drawings(self):
        """The drawings of the product the portal gives: the documents the
        portal report prints, released or under modify, with a PDF to print."""
        self.ensure_one()
        # bin_size: only whether the printout exists is read, not its content
        product = self.sudo().with_context(bin_size=True)
        return [
            document
            for _product, document in product.env[PORTAL_REPORT].getDocument(product, True)
            if (document.printout and document.printout != "None") or isPdf(document.name)
        ]
