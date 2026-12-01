import logging
import time
from datetime import timedelta

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import HttpCase
from odoo.tests.common import TransactionCase, tagged

from odoo.addons.plm.tests.entity_creator import PlmEntityCreator

_logger = logging.getLogger(__name__)


class BomActivityTreeMixin(PlmEntityCreator):
    def _bom(self, product, lines, bom_type="normal"):
        return self.env["mrp.bom"].create(
            {
                "product_tmpl_id": product.product_tmpl_id.id,
                "type": bom_type,
                "bom_line_ids": [
                    (0, 0, {"product_id": component.id, "product_qty": qty, "itemnum": item})
                    for item, (component, qty) in enumerate(lines, start=1)
                ],
            }
        )

    def _activity(self, record, summary, state="draft", days=10, xml_id="plm.mail_activity_plm_activity"):
        activity = self.env["mail.activity"].create(
            {
                "activity_type_id": self.env.ref(xml_id).id,
                "res_model_id": self.env["ir.model"]._get_id(record._name),
                "res_id": record.id,
                "user_id": self.env.uid,
                "summary": summary,
                "date_deadline": fields.Date.context_today(record) + timedelta(days=days),
            }
        )
        activity.plm_state = state
        return activity

    def _assembly(self):
        """ASM > SUB1 > (PRT1, SUB2 > PRT2), ASM > PRT3"""
        self.asm = self.create_product_product("Assembly", "BAT-ASM")
        self.sub_1 = self.create_product_product("Sub 1", "BAT-SUB-1")
        self.sub_2 = self.create_product_product("Sub 2", "BAT-SUB-2")
        self.prt_1 = self.create_product_product("Part 1", "BAT-PRT-1")
        self.prt_2 = self.create_product_product("Part 2", "BAT-PRT-2")
        self.prt_3 = self.create_product_product("Part 3", "BAT-PRT-3")
        # create_product_product names the product after its code
        for product, name in (
            (self.asm, "Assembly"),
            (self.sub_1, "Sub 1"),
            (self.sub_2, "Sub 2"),
            (self.prt_1, "Part 1"),
            (self.prt_2, "Part 2"),
            (self.prt_3, "Part 3"),
        ):
            product.name = name
        self.bom_asm = self._bom(self.asm, [(self.sub_1, 1), (self.prt_3, 2)])
        self._bom(self.sub_1, [(self.prt_1, 3), (self.sub_2, 1)])
        self._bom(self.sub_2, [(self.prt_2, 4)])

    def _kit(self):
        """A second bill of the assembly, a kit: ASM (kit) > KIT1"""
        self.kit_1 = self.create_product_product("Kit 1", "BAT-KIT-1")
        self.kit_1.name = "Kit 1"
        self.bom_kit = self._bom(self.asm, [(self.kit_1, 1)], bom_type="phantom")


@tagged("-standard", "odoo_plm_activity_overview")
class TestBomActivityTree(TransactionCase, BomActivityTreeMixin):
    """get_tree_data: the bills of a product on all their levels, each
    component with its PLM activities, and has_activities on every branch"""

    def setUp(self):
        super().setUp()
        self.tree = self.env["plm.bom.activity.tree"]
        self._assembly()

    def _node(self, node, code):
        for found in self._nodes(node):
            if found.get("code") == code:
                return found
        self.fail("%s is not in the tree" % code)

    def _nodes(self, node):
        yield node
        for child in node["children"]:
            yield from self._nodes(child)

    def test_all_the_levels_are_under_their_parent(self):
        root = self.tree.get_tree_data("product.product", self.asm.id)["root"]
        self.assertEqual(root["code"], "BAT-ASM")
        (bom,) = root["children"]
        self.assertEqual(bom["bom_id"], self.bom_asm.id)
        self.assertEqual([c["code"] for c in bom["children"]], ["BAT-SUB-1", "BAT-PRT-3"])
        sub_1 = bom["children"][0]
        self.assertEqual([c["code"] for c in sub_1["children"]], ["BAT-PRT-1", "BAT-SUB-2"])
        self.assertEqual([c["code"] for c in sub_1["children"][1]["children"]], ["BAT-PRT-2"])
        self.assertEqual(self._node(root, "BAT-PRT-2")["quantity"], 4)
        self.assertEqual(len({n["key"] for n in self._nodes(root)}), 7)

    def test_an_activity_three_levels_down_marks_its_path(self):
        self._activity(self.prt_2, "deep", state="exception")
        root = self.tree.get_tree_data("product.product", self.asm.id)["root"]
        prt_2 = self._node(root, "BAT-PRT-2")
        self.assertEqual([a["summary"] for a in prt_2["activities"]], ["deep"])
        self.assertEqual(prt_2["activities"][0]["state"], "exception")
        for code in ("BAT-ASM", "BAT-SUB-1", "BAT-SUB-2", "BAT-PRT-2"):
            self.assertTrue(self._node(root, code)["has_activities"], code)
        self.assertTrue(root["children"][0]["has_activities"])
        for code in ("BAT-PRT-1", "BAT-PRT-3"):
            self.assertFalse(self._node(root, code)["has_activities"], code)

    def test_the_root_and_template_activities_are_listed(self):
        self._activity(self.asm, "on the variant")
        self._activity(self.prt_3.product_tmpl_id, "on the template")
        root = self.tree.get_tree_data("product.template", self.asm.product_tmpl_id.id)["root"]
        self.assertEqual([a["summary"] for a in root["activities"]], ["on the variant"])
        prt_3 = self._node(root, "BAT-PRT-3")
        self.assertEqual([a["summary"] for a in prt_3["activities"]], ["on the template"])

    def test_late_is_an_open_activity_past_its_deadline(self):
        self._activity(self.prt_1, "late", days=-3)
        self._activity(self.prt_1, "late but done", state="done", days=-3)
        self._activity(self.prt_1, "in time", days=3)
        prt_1 = self._node(
            self.tree.get_tree_data("product.product", self.asm.id)["root"], "BAT-PRT-1"
        )
        late = {a["summary"]: a["late"] for a in prt_1["activities"]}
        self.assertEqual(late, {"late": True, "late but done": False, "in time": False})

    def test_a_done_activity_is_listed(self):
        """keep_done: an activity closed with its feedback is archived, and
        still listed as done"""
        self._activity(self.prt_1, "closed").action_feedback(feedback="ok")
        self._activity(self.prt_1, "still open")
        prt_1 = self._node(
            self.tree.get_tree_data("product.product", self.asm.id)["root"], "BAT-PRT-1"
        )
        listed = {a["summary"]: (a["state"], a["active"]) for a in prt_1["activities"]}
        self.assertEqual(listed, {"closed": ("done", False), "still open": ("draft", True)})
        self.assertTrue(prt_1["has_activities"])

    def test_other_activity_types_are_not_listed(self):
        self._activity(self.prt_1, "a todo", xml_id="mail.mail_activity_data_todo")
        self._activity(
            self.prt_1, "a change request", xml_id="activity_validation.mail_activity_change_request"
        )
        prt_1 = self._node(
            self.tree.get_tree_data("product.product", self.asm.id)["root"], "BAT-PRT-1"
        )
        self.assertEqual([a["summary"] for a in prt_1["activities"]], ["a change request"])

    def test_a_product_without_bill_is_only_its_root(self):
        data = self.tree.get_tree_data("product.product", self.prt_1.id)
        self.assertEqual(data["root"]["children"], [])
        self.assertIn("exception", dict(data["states"]))
        self.assertEqual(data["states"][0][0], "draft")
        self.assertEqual(
            data["activity_type_id"], self.env.ref("plm.mail_activity_plm_activity").id
        )

    def test_a_bill_containing_itself_stops(self):
        """mrp refuses a bill whose line is its own product, so the cycle is
        made through a revision-free self reference written in SQL"""
        sub_2_bom = self.env["mrp.bom"].search([("product_tmpl_id", "=", self.sub_2.product_tmpl_id.id)])
        line = sub_2_bom.bom_line_ids
        self.env.cr.execute(
            "UPDATE mrp_bom_line SET product_id = %s WHERE id = %s", (self.sub_1.id, line.id)
        )
        line.invalidate_recordset()
        root = self.tree.get_tree_data("product.product", self.asm.id)["root"]
        self.assertEqual(
            [c["code"] for c in self._node(root, "BAT-SUB-2")["children"]], ["BAT-SUB-1"]
        )

    def test_each_bill_carries_its_type(self):
        self._kit()
        root = self.tree.get_tree_data("product.template", self.asm.product_tmpl_id.id)["root"]
        self.assertEqual(
            sorted(bom["bom_type_code"] for bom in root["children"]), ["normal", "phantom"]
        )

    def test_a_bill_opens_with_only_itself(self):
        self._kit()
        root = self.tree.get_tree_data("mrp.bom", self.bom_kit.id)["root"]
        self.assertEqual(root["code"], "BAT-ASM")
        (bom,) = root["children"]
        self.assertEqual(bom["bom_id"], self.bom_kit.id)
        self.assertEqual([c["code"] for c in bom["children"]], ["BAT-KIT-1"])
        action = self.bom_kit.action_open_bom_activity_overview()
        self.assertEqual(action["params"], {"res_model": "mrp.bom", "res_id": self.bom_kit.id})

    def test_the_forms_have_the_smart_button(self):
        for model in ("product.template", "product.product", "mrp.bom"):
            arch = self.env[model].get_views([(False, "form")])["views"]["form"]["arch"]
            self.assertIn('name="action_open_bom_activity_overview"', arch, model)

    def test_only_products_open_the_page(self):
        with self.assertRaises(UserError):
            self.tree.get_tree_data("res.partner", self.env.user.partner_id.id)

    def test_the_action_menu_opens_the_page(self):
        action = self.asm.product_tmpl_id.action_open_bom_activity_overview()
        self.assertEqual(action["tag"], "plm_bom_activity_overview")
        self.assertEqual(
            action["params"],
            {"res_model": "product.template", "res_id": self.asm.product_tmpl_id.id},
        )

    def test_a_thousand_components(self):
        """A bill of 1000 components nested on 3 levels: measured, not bound
        to a time, the figure goes to the log"""
        products = [self.create_product_product("P%04d" % i, "BAT-1K-%04d" % i) for i in range(1000)]
        top = self.create_product_product("Top", "BAT-1K-TOP")
        # 10 sub-assemblies of 10 sub-assemblies of 9 parts, and the rest at the top
        index = 0
        top_lines = []
        for _a in range(10):
            sub = products[index]
            index += 1
            sub_lines = []
            for _b in range(9):
                inner = products[index]
                index += 1
                parts = products[index : index + 9]
                index += 9
                self._bom(inner, [(part, 1) for part in parts])
                sub_lines.append((inner, 1))
            self._bom(sub, sub_lines)
            top_lines.append((sub, 1))
        top_lines += [(product, 1) for product in products[index:]]
        self._bom(top, top_lines)
        for product in products[::13]:
            self._activity(product, "check %s" % product.engineering_code)
        start = time.time()
        root = self.tree.get_tree_data("product.product", top.id)["root"]
        elapsed = time.time() - start
        components = sum(1 for node in self._nodes(root) if node.get("bom_line_id"))
        self.assertEqual(components, 1000)
        _logger.info("BoM Activity Overview of 1000 components: %.2f s", elapsed)


@tagged("-standard", "post_install", "-at_install", "odoo_plm_activity_overview")
class TestBomActivityOverviewTour(HttpCase, BomActivityTreeMixin):
    def test_the_overview_page(self):
        self._assembly()
        self._kit()
        self._activity(self.prt_2, "Deep check", state="exception", days=-2)
        self._activity(self.prt_3, "Top check", state="in_progress")
        self._activity(self.kit_1, "Kit check", state="in_progress")
        self._activity(self.prt_3, "Old check").action_feedback(feedback="ok")
        self.start_tour(
            "/odoo/product.product/%s" % self.asm.id,
            "plm_bom_activity_overview_tour",
            login="admin",
        )
