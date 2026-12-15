from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from odoo.addons.plm.tests.test_share_documents import PNG, create_share_documents

STATES = ("draft", "confirmed", "released", "undermodify", "obsoleted")


@tagged("post_install", "-at_install")
class TestPurchaseDocumentsState(TransactionCase):
    """The purchase lines show the shared documents from the workflow state of
    the purchase setting onward; the sale lines are not affected."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product, _without_image, cls.native, cls.step = create_share_documents(
            cls.env, "PLM_PURCHASE_STATE"
        )
        attachment = cls.env["ir.attachment"].with_context(check=False)
        cls.pdf_by_state = {}
        for state in STATES:
            document = attachment.create(
                {
                    "name": f"PLM_PURCHASE_STATE_{state}.dwg",
                    "engineering_code": f"PLM_PURCHASE_STATE_{state}",
                    "engineering_revision": 0,
                    "is_plm": True,
                    "res_model": "plm.access",
                    "res_id": cls.env.ref("plm.plm_basic_access_model").id,
                    "datas": PNG,
                    "printout": PNG,
                }
            )
            document.write({"engineering_state": state})
            cls.env["plm.component.document.rel"].createFromIds(cls.product, document)
            cls.pdf_by_state[state] = document
        cls.has_web3d = "web3d" in cls.product.get_plm_share_documents()

    def _set_from_state(self, value):
        self.env["ir.config_parameter"].sudo().set_param("plm_purchase_widget.from_state", value)

    def _listed(self, kind):
        return {document["id"] for document in self.product.get_plm_purchase_documents()[kind]}

    def _pdf(self, *states):
        return {self.pdf_by_state[state].id for state in states}

    def test_draft_shows_all(self):
        for value in ("draft", False, "nonsense"):
            self._set_from_state(value)
            self.assertEqual(self._listed("pdf"), self._pdf(*STATES) | {self.native.id})
            if self.has_web3d:
                self.assertEqual(self._listed("web3d"), {self.step.id})

    def test_confirmed(self):
        self._set_from_state("confirmed")
        self.assertEqual(
            self._listed("pdf"), self._pdf("confirmed", "released", "undermodify", "obsoleted")
        )
        if self.has_web3d:
            # the CAD document of the 3D model is a draft
            self.assertEqual(self._listed("web3d"), set())

    def test_released(self):
        self._set_from_state("released")
        self.assertEqual(self._listed("pdf"), self._pdf("released", "undermodify", "obsoleted"))
        if self.has_web3d:
            self.assertEqual(self._listed("web3d"), set())
            # the state of the CAD document decides, not the one of the 3D model
            self.native.write({"engineering_state": "released"})
            self.assertEqual(self.step.engineering_state, "draft")
            self.assertEqual(self._listed("web3d"), {self.step.id})

    def test_filtered_document_not_opened(self):
        self._set_from_state("released")
        with self.assertRaises(UserError):
            self.product.action_plm_purchase_open("pdf", self.pdf_by_state["draft"].id)
        action = self.product.action_plm_purchase_open("pdf", self.pdf_by_state["released"].id)
        self.assertEqual(
            action["url"], f"/plm/ir_attachment_printout/{self.pdf_by_state['released'].id}"
        )

    def test_sale_documents_not_filtered(self):
        self._set_from_state("released")
        listed = {document["id"] for document in self.product.get_plm_share_documents()["pdf"]}
        self.assertEqual(listed, self._pdf(*STATES) | {self.native.id})
        self.product.action_plm_share_open("pdf", self.pdf_by_state["draft"].id)
