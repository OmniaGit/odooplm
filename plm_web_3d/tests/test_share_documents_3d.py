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
from odoo.tests import HttpCase, tagged

from odoo.addons.plm.tests.test_share_documents import create_share_documents, share_document


@tagged("post_install", "-at_install")
class TestShareDocuments3d(HttpCase):
    """The 3D web model among the shared documents: one, the first of .glb,
    .3mf, .obj, .stl; the native CAD files are never offered, opened nor sent."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product, cls.product_without_image, cls.native, cls.drawing = create_share_documents(
            cls.env, "PLM-SHARE-3D"
        )
        # a .3mf and a .stl linked to the product, a .glb child of the model
        cls.stl = share_document(cls.env, "PLM-SHARE-3D.stl", cls.product)
        cls.web3mf = share_document(cls.env, "PLM-SHARE-3D.3mf", cls.product)
        cls.glb = share_document(cls.env, "PLM-SHARE-3D.glb")
        cls.env["ir.attachment.relation"].create(
            {"parent_id": cls.native.id, "child_id": cls.glb.id, "link_kind": "Web3DTree"}
        )

    def test_one_3d_file_by_priority(self):
        # the .glb (a Web3DTree child of the native model) before .3mf and .stl
        self.assertEqual(self.product._plm_share_document("web3d"), self.glb)
        self.env["ir.attachment.relation"].search([("child_id", "=", self.glb.id)]).unlink()
        self.assertEqual(self.product._plm_share_document("web3d"), self.web3mf)
        self.web3mf.linkedcomponents = False
        self.assertEqual(self.product._plm_share_document("web3d"), self.stl)

    def test_web3d_listed(self):
        for product in (self.product, self.product.product_tmpl_id):
            info = product.get_plm_share_documents()
            self.assertTrue(info["web3d"])
            self.assertTrue(info["pdf"])
        info = self.product_without_image.product_tmpl_id.get_plm_share_documents()
        self.assertEqual(info, {"unique": False, "web3d": False, "pdf": False})

    def test_actions(self):
        action = self.product.product_tmpl_id.action_plm_share_open("web3d")
        self.assertTrue(action["url"].startswith("/plm/show_treejs_model?"))
        self.assertIn(f"document_id={self.glb.id}", action["url"])
        with self.assertRaises(UserError):
            self.product_without_image.action_plm_share_open("web3d")

    def test_viewer_does_not_send_native_file(self):
        # has_web3d is true for the native model (it has a Web3DTree child)
        self.assertTrue(self.native.has_web3d)
        self.authenticate("admin", "admin")
        response = self.url_open(f"/plm/download_treejs_model?document_id={self.native.id}")
        self.assertEqual(response.status_code, 500)
        response = self.url_open(f"/plm/download_treejs_model?document_id={self.glb.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"content of PLM-SHARE-3D.glb")
