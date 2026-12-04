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
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from odoo.addons.plm.tests.entity_creator import DUMMY_CONTENT

# 1x1 pixel PNG
PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def share_document(env, name, product=None, printout=False):
    document = env["ir.attachment"].create(
        {
            "name": name,
            "engineering_code": name,
            "datas": DUMMY_CONTENT,
            "is_plm": True,
            "printout": DUMMY_CONTENT if printout else False,
        }
    )
    if product:
        document.linkedcomponents = product
    return document


def create_share_documents(env, prefix):
    """A product with an image, its native model and its drawing with the
    printout, and a product without image nor documents."""
    product = env["product.product"].create(
        {"name": f"{prefix} with image", "image_1920": PNG, "sale_ok": True, "purchase_ok": True}
    )
    product_without_image = env["product.product"].create(
        {"name": f"{prefix} without image", "sale_ok": True, "purchase_ok": True}
    )
    native = share_document(env, f"{prefix}.sldprt", product)
    drawing = share_document(env, f"{prefix}.slddrw", product, printout=True)
    return product, product_without_image, native, drawing


@tagged("post_install", "-at_install")
class TestShareDocuments(TransactionCase):
    """The documents a product shares outside engineering: the PDF of its
    drawing; the native CAD files are never opened from there."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product, cls.product_without_image, cls.native, cls.drawing = create_share_documents(
            cls.env, "PLM-SHARE"
        )

    def test_pdf_listed(self):
        for product in (self.product, self.product.product_tmpl_id):
            info = product.get_plm_share_documents()
            self.assertTrue(info["unique"])
            self.assertEqual(info["pdf"]["id"], self.drawing.id)
        info = self.product_without_image.product_tmpl_id.get_plm_share_documents()
        self.assertFalse(info["unique"])
        self.assertFalse(info["pdf"])

    def test_actions(self):
        action = self.product.product_tmpl_id.action_plm_share_open("pdf")
        self.assertEqual(action["url"], f"/plm/ir_attachment_printout/{self.drawing.id}")
        with self.assertRaises(UserError):
            self.product_without_image.action_plm_share_open("pdf")
        with self.assertRaises(UserError):
            # not a kind of shared document
            self.product.action_plm_share_open("native")
