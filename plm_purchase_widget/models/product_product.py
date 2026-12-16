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
"""The documents the purchase order lines show: the shared documents of the
product (plm), from the workflow state of the purchase setting onward."""
from odoo import models

FROM_STATE_PARAM = "plm_purchase_widget.from_state"
FROM_STATES = ("draft", "confirmed", "released")
# the workflow order; under modify is a released document being modified
STATE_ORDER = {"draft": 0, "confirmed": 1, "released": 2, "undermodify": 2, "obsoleted": 3}
# the context key that turns the filter on, set by the purchase methods only
FROM_STATE_CONTEXT = "plm_purchase_from_state"


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_purchase_from_state(self):
        """The state from which the purchase lines show the documents."""
        value = self.env["ir.config_parameter"].sudo().get_param(FROM_STATE_PARAM, "draft")
        return value if value in FROM_STATES else "draft"

    def _plm_purchase_state_documents(self, kind, document):
        """The documents whose state decides: a 3D web model written beside a
        CAD document (Web3DTree) is a support file, that document decides."""
        if kind == "web3d":
            relations = document.sudo().parent_relation_ids
            parents = relations.filtered(lambda rel: rel.link_kind == "Web3DTree").parent_id
            return parents or document.sudo()
        return document.sudo()

    def _plm_share_candidates(self, kind, documents):
        documents = super()._plm_share_candidates(kind, documents)
        from_state = self.env.context.get(FROM_STATE_CONTEXT)
        if not from_state:
            return documents
        minimum = STATE_ORDER[from_state]
        return documents.filtered(
            lambda document: any(
                STATE_ORDER.get(state_document.engineering_state, 0) >= minimum
                for state_document in self._plm_purchase_state_documents(kind, document)
            )
        )

    def _plm_purchase_context(self):
        return self.with_context(**{FROM_STATE_CONTEXT: self._plm_purchase_from_state()})

    def get_plm_purchase_documents(self):
        """What the purchase line widget shows for the product: the shared
        documents, from the state of the purchase setting onward."""
        self.ensure_one()
        return self._plm_purchase_context().get_plm_share_documents()

    def action_plm_purchase_open(self, kind):
        """Open the shared document of that kind, under the same rule."""
        self.ensure_one()
        return self._plm_purchase_context().action_plm_share_open(kind)
