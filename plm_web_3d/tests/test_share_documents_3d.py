from odoo.exceptions import UserError
from odoo.tests import HttpCase, tagged

from odoo.addons.plm.tests.test_share_documents import create_share_documents


@tagged("post_install", "-at_install")
class TestShareDocuments3d(HttpCase):
    """The 3D web models among the shared documents: support files only, the
    native CAD files are never listed, opened nor sent by the viewer."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product, _without_image, cls.native, cls.step = create_share_documents(
            cls.env, "PLM_SHARE_3D"
        )
        cls.web3d = cls.env["ir.attachment"].with_context(check=False)._save_extra_file(
            b"glb",
            "PLM_SHARE_3D_PART_GLB",
            file_name="plm_share_3d_part.glb",
            product_id=cls.product.id,
        )
        cls.env["ir.attachment.relation"].create(
            {"parent_id": cls.native.id, "child_id": cls.web3d.id, "link_kind": "Web3DTree"}
        )

    def test_web3d_listed(self):
        for product in (self.product, self.product.product_tmpl_id):
            info = product.get_plm_share_documents()
            self.assertEqual(
                {document["id"] for document in info["web3d"]}, {self.step.id, self.web3d.id}
            )
            self.assertEqual([document["id"] for document in info["pdf"]], [self.native.id])

    def test_native_file_is_never_opened(self):
        with self.assertRaises(UserError):
            self.product.action_plm_share_open("web3d", self.native.id)
        action = self.product.action_plm_share_open("web3d", self.web3d.id)
        self.assertTrue(action["url"].startswith("/plm/show_treejs_model?"))
        self.assertIn(f"document_id={self.web3d.id}", action["url"])

    def test_viewer_does_not_send_native_file(self):
        # has_web3d is true for the native file (it has a Web3DTree child)
        self.assertTrue(self.native.has_web3d)
        self.authenticate("admin", "admin")
        response = self.url_open(f"/plm/download_treejs_model?document_id={self.native.id}")
        self.assertEqual(response.status_code, 500)
        response = self.url_open(f"/plm/download_treejs_model?document_id={self.web3d.id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"glb")
