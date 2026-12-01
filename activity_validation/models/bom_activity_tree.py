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
from itertools import count

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import html2plaintext

from odoo.addons.plm.report.bom_structure import get_bom_report

ACTIVITY_TYPES = (
    "activity_validation.mail_activity_change_request",
    "plm.mail_activity_plm_activity",
)
CLOSED_STATES = ("done", "cancel")
NOTE_LENGTH = 200


class PlmBomActivityTree(models.AbstractModel):
    """
    The BoM Activity Overview: a product, its bills of material on all their
    levels, and on every component its PLM activities (Change Request and PLM
    Activity, the ones still active).

    The bills are walked by get_bom_report of plm, the walk of the PLM BoM
    structure report: lines in item order, each component going down into its
    bill of the same type. Every node says whether it or a node under it has
    activities, so the page can hide the branches without any.
    """

    _name = "plm.bom.activity.tree"
    _description = "BoM Activity Overview"

    @api.model
    def action_open(self, record):
        """The BoM Activity Overview page of one product or template."""
        record.ensure_one()
        return {
            "type": "ir.actions.client",
            "tag": "plm_bom_activity_overview",
            "name": _("Bom Activities Dashboard"),
            "params": {"res_model": record._name, "res_id": record.id},
        }

    @api.model
    def get_tree_data(self, res_model, res_id):
        """What the BoM Activity Overview page shows for a product.product, a
        product.template (all their bills) or a mrp.bom (that bill only)."""
        if res_model not in ("product.product", "product.template", "mrp.bom"):
            raise UserError(_("The Bom Activities Dashboard opens from a product or a bill."))
        record = self.env[res_model].browse(res_id).exists()
        if not record:
            raise UserError(_("This product does not exist anymore."))
        if res_model == "mrp.bom":
            product = record.product_id or record.product_tmpl_id.product_variant_id
            boms = record
        elif res_model == "product.template":
            product = record.product_variant_id
            boms = record.bom_ids
        else:
            product = record
            boms = product.bom_ids
        keys = count(1)
        root = self._product_node(product, next(keys))
        root["bom_count"] = 0
        for bom in boms:
            root["children"].append(self._bom_node(bom, keys))
            root["bom_count"] += 1
        self._set_activities(root)
        return {
            "root": root,
            "today": fields.Date.to_string(fields.Date.context_today(self)),
            # [[code, label]] in the order of the selection: a state added later
            # by another module gets its own counter on the page
            "states": [
                list(item)
                for item in self.env["mail.activity"]
                ._fields["plm_state"]
                ._description_selection(self.env)
            ],
            "activity_type_id": self.env.ref("plm.mail_activity_plm_activity").id,
        }

    # ------------------------------------------------------------- nodes
    @api.model
    def _product_node(self, product, key):
        return {
            "key": "n%s" % key,
            "product_id": product.id,
            "template_id": product.product_tmpl_id.id,
            "code": product.engineering_code or product.default_code or "",
            "revision": product.engineering_revision,
            "name": product.name or "",
            "activities": [],
            "has_activities": False,
            "children": [],
        }

    @api.model
    def _bom_node(self, bom, keys):
        """A bill of the product, its lines on all their levels under it."""
        node = {
            "key": "n%s" % next(keys),
            "bom_id": bom.id,
            "name": bom.display_name,
            "bom_type": dict(bom._fields["type"]._description_selection(self.env)).get(
                bom.type, bom.type
            ),
            "bom_type_code": bom.type,
            "has_activities": False,
            "children": [],
        }
        # rows come parents first, each with its level: the last node seen at
        # level n - 1 is the parent of a row at level n
        parents = {0: node}
        for row in get_bom_report(bom, recursion=True):
            line = row["lineBrws"]
            child = self._product_node(line.product_id, next(keys))
            child.update(
                {
                    "bom_line_id": line.id,
                    "itemnum": line.itemnum,
                    "quantity": line.product_qty,
                    "uom": line.product_uom_id.name or "",
                }
            )
            parents[row["level"] - 1]["children"].append(child)
            parents[row["level"]] = child
        return node

    # -------------------------------------------------------- activities
    @api.model
    def _walk(self, node):
        yield node
        for child in node["children"]:
            yield from self._walk(child)

    @api.model
    def _activity_type_ids(self):
        return [
            activity_type.id
            for activity_type in (self.env.ref(xml_id, False) for xml_id in ACTIVITY_TYPES)
            if activity_type
        ]

    @api.model
    def _set_activities(self, root):
        """One search for the activities of every product of the tree, on the
        variant and on its template, then has_activities from the leaves up."""
        product_nodes = [node for node in self._walk(root) if "product_id" in node]
        product_ids = {node["product_id"] for node in product_nodes}
        template_ids = {node["template_id"] for node in product_nodes}
        # a done activity of these types is archived (keep_done): read them too
        activities = self.env["mail.activity"].with_context(active_test=False).search(
            [
                ("activity_type_id", "in", self._activity_type_ids()),
                "|",
                "&",
                ("res_model", "=", "product.product"),
                ("res_id", "in", list(product_ids)),
                "&",
                ("res_model", "=", "product.template"),
                ("res_id", "in", list(template_ids)),
            ],
            order="date_deadline, id",
        )
        today = fields.Date.context_today(self)
        by_record = {}
        for activity in activities:
            by_record.setdefault((activity.res_model, activity.res_id), []).append(
                self._activity_values(activity, today)
            )
        for node in product_nodes:
            node["activities"] = by_record.get(
                ("product.product", node["product_id"]), []
            ) + by_record.get(("product.template", node["template_id"]), [])
        self._set_has_activities(root)

    @api.model
    def _set_has_activities(self, node):
        has_activities = bool(node.get("activities"))
        for child in node["children"]:
            # every child is walked: each one needs its own flag
            has_activities = self._set_has_activities(child) or has_activities
        node["has_activities"] = has_activities
        return has_activities

    @api.model
    def _activity_values(self, activity, today):
        note = html2plaintext(activity.note or "").strip()
        if len(note) > NOTE_LENGTH:
            note = note[: NOTE_LENGTH - 1] + "…"
        return {
            "id": activity.id,
            "summary": activity.summary or activity.activity_type_id.name or "",
            "note": note,
            "state": activity.plm_state or "draft",
            "date_deadline": fields.Date.to_string(activity.date_deadline),
            "late": bool(
                activity.date_deadline
                and activity.date_deadline < today
                and activity.plm_state not in CLOSED_STATES
            ),
            "active": activity.active,
            "creator": activity.create_uid.name or "",
            "assigned": activity.user_id.name or "",
        }
