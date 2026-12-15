"""The documents the purchase order lines show: the shared documents of the
product (plm), from the workflow state of the purchase setting onward."""
from odoo import models

from odoo.addons.plm.models.ir_attachment_relations import SUPPORT_LINK_KINDS

FROM_STATE_PARAM = "plm_purchase_widget.from_state"
FROM_STATES = ("draft", "confirmed", "released")
# the workflow order; under modify is a released document being modified
STATE_ORDER = {"draft": 0, "confirmed": 1, "released": 2, "undermodify": 2, "obsoleted": 3}


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_purchase_from_state(self):
        """The state from which the purchase lines show the documents."""
        value = self.env["ir.config_parameter"].sudo().get_param(FROM_STATE_PARAM, "draft")
        return value if value in FROM_STATES else "draft"

    def _plm_purchase_state_documents(self, kind, document):
        """The documents whose state decides: a 3D web model is a support
        file, the CAD document it comes from decides."""
        if kind == "web3d":
            parents = document.parent_relation_ids.filtered(
                lambda relation: relation.link_kind in SUPPORT_LINK_KINDS
            ).parent_id
            return parents or document
        return document

    def _plm_purchase_documents(self):
        """The shared documents ({kind: ir.attachment}), from the state of
        the purchase setting onward."""
        self.ensure_one()
        minimum = STATE_ORDER[self._plm_purchase_from_state()]
        result = {}
        for kind, documents in self.sudo()._plm_share_documents().items():
            result[kind] = documents.filtered(
                lambda document, kind=kind: any(
                    STATE_ORDER.get(state_document.engineering_state, 0) >= minimum
                    for state_document in self._plm_purchase_state_documents(kind, document)
                )
            )
        return result

    def get_plm_purchase_documents(self):
        """What the purchase line widget shows for the product."""
        self.ensure_one()
        return self._plm_share_info(self._plm_purchase_documents())

    def action_plm_purchase_open(self, kind, document_id):
        """Open a document listed by get_plm_purchase_documents, and only those."""
        self.ensure_one()
        return self._plm_share_open(self._plm_purchase_documents(), kind, document_id)
