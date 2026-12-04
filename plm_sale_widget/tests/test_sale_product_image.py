# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, ERP-PLM-CAD Open Source Solutions
#    Copyright (C) 2011-2026 https://OmniaSolutions.website
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
from odoo.tests import HttpCase, tagged

from odoo.addons.plm.tests.share_widget_tour import share_widget_check_code
from odoo.addons.plm.tests.test_share_documents import create_share_documents, share_document


@tagged("post_install", "-at_install", "plm_sale_widget")
class TestSaleProductImage(HttpCase):
    """The product of a sale order line shows its image and the buttons of
    its shared documents."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        product, product_without_image, _native, _drawing = create_share_documents(
            cls.env, "PLM-SALE-WIDGET"
        )
        # a 3D web model, shown only with plm_web_3d
        share_document(cls.env, "PLM-SALE-WIDGET.stl", product)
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
        # Odoo 20 shows the product of the line in its description (label)
        code = share_widget_check_code(".o_field_widget[name='label']", expect_3d)
        self.browser_js(f"/odoo/sale.order/{self.order.id}", code, login="admin")
