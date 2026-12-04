from odoo.tests import HttpCase, tagged

from odoo.addons.plm.tests.share_widget_tour import share_widget_check_code
from odoo.addons.plm.tests.test_share_documents import create_share_documents


@tagged("post_install", "-at_install")
class TestSaleProductImage(HttpCase):
    """The product of a sale order line shows its image and the buttons of
    its shared documents."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        product, product_without_image, _native, _step = create_share_documents(
            cls.env, "PLM_SALE_WIDGET"
        )
        partner = cls.env["res.partner"].create({"name": "PLM sale widget customer"})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "order_line": [
                    (0, 0, {"product_id": product.id, "product_uom_qty": 1}),
                    (0, 0, {"product_id": product_without_image.id, "product_uom_qty": 1}),
                ],
            }
        )

    def test_order_line_buttons(self):
        expect_3d = "plm_web_3d" in self.env.registry._init_modules
        code = share_widget_check_code("td[name='product_template_id']", expect_3d)
        self.browser_js(f"/odoo/sale.order/{self.order.id}", code, login="admin")
