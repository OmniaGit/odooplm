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

from odoo.addons.plm.tests.test_share_documents import share_document

STATES = ("draft", "confirmed", "released", "undermodify", "obsoleted")


@tagged("post_install", "-at_install", "plm_purchase_widget")
class TestPurchaseDocumentsState(TransactionCase):
    """The purchase lines show the shared documents from the workflow state of
    the purchase setting onward; the sale lines are not affected."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product = cls.env["product.product"].create(
            {"name": "PLM-PURCHASE-STATE", "purchase_ok": True, "sale_ok": True}
        )
        # one drawing per state, the draft one first: the first drawing is
        # shared, so a filter applied after the choice would show nothing
        cls.drawing = {}
        for state in STATES:
            document = share_document(
                cls.env, f"PLM-PURCHASE-STATE-{state}.slddrw", cls.product, printout=True
            )
            document.write({"engineering_state": state})
            cls.drawing[state] = document
        cls.has_web3d = "web3d" in cls.product._plm_share_kinds()
        if cls.has_web3d:
            # a 3D web model written beside a draft CAD model
            cls.native = share_document(cls.env, "PLM-PURCHASE-STATE.sldprt", cls.product)
            cls.web_model = share_document(cls.env, "PLM-PURCHASE-STATE.stl")
            cls.env["ir.attachment.relation"].create(
                {
                    "parent_id": cls.native.id,
                    "child_id": cls.web_model.id,
                    "link_kind": "Web3DTree",
                }
            )

    def _set_from_state(self, value):
        self.env["ir.config_parameter"].sudo().set_param("plm_purchase_widget.from_state", value)

    def _shared(self, kind):
        return self.product._plm_purchase_context()._plm_share_document(kind)

    def _opened(self, kind):
        return self.product.action_plm_purchase_open(kind)["url"]

    def test_draft_shows_all(self):
        for value in ("draft", False, "nonsense"):
            self._set_from_state(value)
            self.assertEqual(self._shared("pdf"), self.drawing["draft"])
            if self.has_web3d:
                self.assertEqual(self._shared("web3d"), self.web_model)

    def test_confirmed(self):
        self._set_from_state("confirmed")
        self.assertEqual(self._shared("pdf"), self.drawing["confirmed"])
        if self.has_web3d:
            # the CAD model of the 3D web model is a draft
            self.assertFalse(self._shared("web3d"))

    def test_released(self):
        self._set_from_state("released")
        self.assertEqual(self._shared("pdf"), self.drawing["released"])
        self.assertTrue(self.product.get_plm_purchase_documents()["pdf"])
        self.assertEqual(
            self._opened("pdf"), f"/plm/ir_attachment_printout/{self.drawing['released'].id}"
        )
        if self.has_web3d:
            self.assertFalse(self._shared("web3d"))
            self.assertFalse(self.product.get_plm_purchase_documents()["web3d"])
            with self.assertRaises(UserError):
                self.product.action_plm_purchase_open("web3d")
            # the state of the CAD model decides, not the one of the 3D web model
            self.native.write({"engineering_state": "released"})
            self.assertEqual(self.web_model.engineering_state, "draft")
            self.assertEqual(self._shared("web3d"), self.web_model)

    def test_nothing_from_state(self):
        product = self.env["product.product"].create({"name": "PLM-PURCHASE-STATE draft only"})
        share_document(self.env, "PLM-PURCHASE-STATE-ONLY.slddrw", product, printout=True)
        self._set_from_state("released")
        self.assertFalse(product.get_plm_purchase_documents()["pdf"])
        with self.assertRaises(UserError):
            product.action_plm_purchase_open("pdf")
        # the sale lines show it
        self.assertTrue(product.get_plm_share_documents()["pdf"])

    def test_sale_documents_not_filtered(self):
        self._set_from_state("released")
        self.assertEqual(self.product._plm_share_document("pdf"), self.drawing["draft"])
        self.assertEqual(
            self.product.action_plm_share_open("pdf")["url"],
            f"/plm/ir_attachment_printout/{self.drawing['draft'].id}",
        )
