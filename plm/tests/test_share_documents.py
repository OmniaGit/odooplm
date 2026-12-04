from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

# 1x1 pixel PNG
PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def create_share_documents(env, prefix):
    """A product with an image, a native CAD file with a printout and its
    STEP conversion (support file), and a product without image."""
    product = env["product.product"].create({"name": f"{prefix} with image", "image_1920": PNG})
    product_without_image = env["product.product"].create({"name": f"{prefix} without image"})
    attachment = env["ir.attachment"].with_context(check=False)
    native = attachment.create(
        {
            "name": f"{prefix}_part.ipt",
            "engineering_code": f"{prefix}_PART",
            "engineering_revision": 0,
            "is_plm": True,
            "res_model": "plm.access",
            "res_id": env.ref("plm.plm_basic_access_model").id,
            "datas": PNG,
            "printout": PNG,
        }
    )
    env["plm.component.document.rel"].createFromIds(product, native)
    step = attachment._save_extra_file(
        b"step",
        f"{prefix}_PART_STEP",
        file_name=f"{prefix}_part.step",
        related_attachment_id=native.id,
        product_id=product.id,
    )
    return product, product_without_image, native, step


@tagged("post_install", "-at_install")
class TestShareDocuments(TransactionCase):
    """The documents a product shares outside engineering: the PDF of its
    drawings; the native CAD files are never opened from there."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product, cls.product_without_image, cls.native, cls.step = create_share_documents(
            cls.env, "PLM_SHARE"
        )

    def test_pdf_listed(self):
        for product in (self.product, self.product.product_tmpl_id):
            info = product.get_plm_share_documents()
            self.assertTrue(info["unique"])
            self.assertEqual([document["id"] for document in info["pdf"]], [self.native.id])
        info = self.product_without_image.product_tmpl_id.get_plm_share_documents()
        self.assertFalse(info["unique"])
        self.assertEqual(info["pdf"], [])

    def test_only_listed_documents_open(self):
        action = self.product.product_tmpl_id.action_plm_share_open("pdf", self.native.id)
        self.assertEqual(action["url"], f"/plm/ir_attachment_printout/{self.native.id}")
        with self.assertRaises(UserError):
            # not a PDF of the product
            self.product.action_plm_share_open("pdf", self.step.id)
        with self.assertRaises(UserError):
            # not a kind of shared document
            self.product.action_plm_share_open("native", self.native.id)
