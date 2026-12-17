# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, ERP-PLM-CAD Open Source Solutions
#    Copyright (C) 2011-2026 https://OmniaSolutions.website
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Lesser General Public License for more details.
#
#    You should have received a copy of the GNU Lesser General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
from unittest.mock import patch

from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.plm.tests.entity_creator import PlmEntityCreator

#
# --test-tags=odoo_plm_save_relation_empty_bom
#


@tagged("-standard", "odoo_plm", "odoo_plm_save_relation_empty_bom")
class PlmSaveRelationEmptyBom(TransactionCase, PlmEntityCreator):
    """A CAD save that leaves an assembly without children deletes its BoM.

    The save must not touch the deleted BoM afterwards: it raised
    MissingError (Unical, ticket 32760) and the whole save was rolled back.
    """

    def setUp(self):
        super().setUp()
        self.mrp_bom = self.env["mrp.bom"]
        self.parent = self.create_product_product("empty_bom_parent", "EMPTY-BOM-P")
        self.child = self.create_product_product("empty_bom_child", "EMPTY-BOM-C")
        self.document = self.create_document(
            "EMPTY-BOM-P.asm", "EMPTY-BOM-P", "3d"
        )
        self.child_document = self.create_document(
            "EMPTY-BOM-C.par", "EMPTY-BOM-C", "3d"
        )

    def _save(self, children):
        parent_tuple = (self.document.id, self.parent.id, self.document.id)
        return self.mrp_bom.saveRelationNew((parent_tuple, children))

    def _boms(self):
        return self.mrp_bom.search(
            [("product_tmpl_id", "=", self.parent.product_tmpl_id.id)]
        )

    def test_save_without_children_deletes_the_bom(self):
        self._save([(self.child.id, self.child_document.id, {"product_qty": 1})])
        bom = self._boms()
        self.assertEqual(len(bom), 1)
        self.assertEqual(bom.bom_line_ids.product_id, self.child)

        self.assertTrue(self._save([]))
        self.assertFalse(bom.exists())
        self.assertFalse(self._boms())

    def test_after_save_hook_never_gets_the_deleted_bom(self):
        """A custom afterSaveRelationNew (Euromacchine) gets live BoMs only."""
        received = []

        def after_save(model, bom):
            received.append(bom)
            bom.product_tmpl_id  # reads the BoM, as a custom hook does

        self._save([(self.child.id, self.child_document.id, {"product_qty": 1})])
        with patch.object(
            type(self.mrp_bom), "afterSaveRelationNew", after_save, create=True
        ):
            self.assertTrue(self._save([]))
        self.assertFalse(self._boms())
        self.assertFalse([bom for bom in received if not bom.exists()])
