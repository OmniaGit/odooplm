import base64
import io
import zipfile

from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools.pdf import PdfFileReader

from odoo.addons.plm.models.utils import getEmptyDocument


@tagged("post_install", "-at_install")
class TestPortalDownload(HttpCase):
    """The portal ZIP of a purchase order holds the released drawings only:
    no file for a product without one, never an empty PDF."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.portal_user = new_test_user(
            cls.env,
            login="plm_purchase_share_portal",
            groups="base.group_portal,plm_purchase_share.group_plm_purchase_portal_user",
        )
        attachment = cls.env["ir.attachment"].with_context(check=False)
        product_obj = cls.env["product.product"]
        cls.released = product_obj.create({"name": "PLM_PURCHASE_SHARE released"})
        cls.draft = product_obj.create({"name": "PLM_PURCHASE_SHARE draft"})
        cls.no_drawing = product_obj.create({"name": "PLM_PURCHASE_SHARE no drawing"})
        cls.released_no_pdf = product_obj.create({"name": "PLM_PURCHASE_SHARE no pdf"})
        pdf = base64.b64encode(getEmptyDocument())
        for product, state, printout in (
            (cls.released, "released", pdf),
            (cls.draft, "draft", pdf),
            (cls.released_no_pdf, "released", False),
        ):
            document = attachment.create(
                {
                    "name": f"{product.name}.dwg",
                    "engineering_code": product.name,
                    "engineering_revision": 0,
                    "is_plm": True,
                    "res_model": "plm.access",
                    "res_id": cls.env.ref("plm.plm_basic_access_model").id,
                    "datas": pdf,
                    "printout": printout,
                }
            )
            document.write({"engineering_state": state})
            cls.env["plm.component.document.rel"].createFromIds(product, document)
        cls.partner = cls.portal_user.partner_id

    def _order(self, products):
        return self.env["purchase.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (0, 0, {"product_id": product.id, "product_qty": 1})
                    for product in products
                ],
            }
        )

    def _download(self, order):
        self.authenticate(self.portal_user.login, self.portal_user.login)
        return self.url_open(f"/my/purchase/{order.id}/download_docs", allow_redirects=False)

    def test_zip_only_released_drawings(self):
        # the released product twice: one file
        order = self._order(
            self.released + self.draft + self.no_drawing + self.released_no_pdf + self.released
        )
        response = self._download(order)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "application/zip")
        with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
            self.assertEqual(zip_file.namelist(), [f"{self.released.display_name}.pdf"])
            pdf = zip_file.read(zip_file.namelist()[0])
        # the drawing, stamped with its state; an empty PDF has no stamp
        pages = PdfFileReader(io.BytesIO(pdf)).pages
        self.assertEqual(len(pages), 1)
        self.assertIn("State: released", pages[0].extract_text())

    def test_zip_without_released_drawings(self):
        order = self._order(self.draft + self.no_drawing)
        response = self._download(order)
        # back to the order, no empty ZIP, and the order tells why
        self.assertIn(response.status_code, (302, 303))
        location = response.headers["Location"]
        self.assertIn(f"/my/purchase/{order.id}", location)
        self.assertIn("plm_download=no_drawings", location)
        page = self.url_open(location)
        self.assertEqual(page.status_code, 200)
        self.assertIn('id="plm_download_no_drawings"', page.text)
        # not shown on the order page otherwise
        page = self.url_open(order.get_portal_url())
        self.assertNotIn('id="plm_download_no_drawings"', page.text)

    def test_zip_other_vendor_order(self):
        other = self.env["res.partner"].create({"name": "PLM_PURCHASE_SHARE other vendor"})
        order = self._order(self.released)
        order.partner_id = other
        response = self._download(order)
        self.assertIn(response.status_code, (302, 303))
        self.assertTrue(response.headers["Location"].endswith("/my"))

    def test_order_page_line_icons(self):
        order = self._order(self.released + self.draft + self.no_drawing + self.released_no_pdf)
        self.authenticate(self.portal_user.login, self.portal_user.login)
        page = self.url_open(order.get_portal_url())
        self.assertEqual(page.status_code, 200)
        # the download button only for the product with a PDF to print
        self.assertIn(f"/report/html/plm.product_production_pdf_latest/{self.released.id}", page.text)
        self.assertNotIn(
            f"/report/html/plm.product_production_pdf_latest/{self.released_no_pdf.id}", page.text
        )
        # released without a PDF: red icon, with its own tooltip
        self.assertEqual(page.text.count('title="Released drawing without a PDF to print"'), 1)
        # draft and no drawing: red icon, not released
        self.assertEqual(page.text.count('title="Document not already released"'), 2)
