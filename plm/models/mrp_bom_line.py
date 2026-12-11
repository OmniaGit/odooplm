##############################################################################
#
#    OmniaSolutions, Your own solutions
#    Copyright (C) 2010 OmniaSolutions (<https://www.omniasolutions.website>). All Rights Reserved
#    $Id$
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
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
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class MrpBomLineExtension(models.Model):
    _inherit = "mrp.bom.line"
    _order = "itemnum"

    def read(self, fields=[], load="_classic_read"):
        fields = self.plm_sanitize(fields)
        return super(MrpBomLineExtension, self).read(fields=fields, load=load)

    @api.model_create_multi
    def create(self, vals):
        to_create = []
        for vals_dict in vals:
            vals = self.plm_sanitize(vals_dict)
            to_create.append(vals)
        return super().create(to_create)

    def write(self, vals):
        vals = self.plm_sanitize(vals)
        ret = super(MrpBomLineExtension, self).write(vals)
        for line in self:
            line.bom_id.rebase_bom_weight()
        return ret

    @api.depends("bom_id.type")
    def _compute_child_bom_id(self):
        """
        A line of a BoM that is not for production (engineering, spare...)
        descends into the BoM of the same type of its component, so that the
        structure, the BoM overview and the sub assemblies of such a BoM stay
        whole; the standard search no longer finds those types.
        """
        bom_obj = self.env["mrp.bom"]
        non_production_types = bom_obj._plm_non_production_bom_types()
        same_type_lines = self.filtered(
            lambda line: line.bom_id.type in non_production_types
        )
        super(MrpBomLineExtension, self - same_type_lines)._compute_child_bom_id()
        grouped_lines = same_type_lines.grouped(lambda line: line.bom_id.type)
        for bom_type, lines in grouped_lines.items():
            bom_by_product = bom_obj._bom_find(lines.product_id, bom_type=bom_type)
            for line in lines:
                line.child_bom_id = bom_by_product.get(line.product_id, False)

    def _get_child_bom_lines(self):
        """
        If the BOM line refers to a BOM, return the ids of the child BOM lines
        """
        bom_obj = self.env["mrp.bom"]
        for bom_line in self:
            for bom_id in self.search(
                [
                    ("product_id", "=", bom_line.product_id.id),
                    ("product_tmpl_id", "=", bom_line.product_id.product_tmpl_id.id),
                    ("type", "=", bom_line.type),
                ]
            ):
                child_bom = bom_obj.browse(bom_id)
                for child_bom_line in child_bom.bom_line_ids:
                    child_bom_line._get_child_bom_lines()
                self.child_line_ids = [x.id for x in child_bom.bom_line_ids]
                return
            else:
                self.child_line_ids = False

    def get_related_boms(self):
        for bom_line in self:
            if not bom_line.product_id:
                bom_line.related_bom_id = []
            else:
                if not bom_line.hasChildBoms:
                    return []
                return self.env["mrp.bom"].search(
                    [
                        (
                            "product_tmpl_id",
                            "=",
                            bom_line.product_id.product_tmpl_id.id,
                        ),
                        ("type", "=", [bom_line.type, "subcontract", "phantom"]),
                        ("active", "=", True),
                    ]
                )

    @api.depends("product_id")
    def _has_children_boms(self):
        for bom_line in self:
            if not bom_line.product_id:
                bom_line.hasChildBoms = False
            else:
                num_boms = self.env["mrp.bom"].search_count(
                    [
                        (
                            "product_tmpl_id",
                            "=",
                            bom_line.product_id.product_tmpl_id.id,
                        ),
                        (
                            "type",
                            "in",
                            [bom_line.bom_id.type, "subcontract", "phantom"],
                        ),
                        ("active", "=", True),
                    ]
                )
                if num_boms:
                    bom_line.hasChildBoms = True
                else:
                    bom_line.hasChildBoms = False

    @api.depends("product_id")
    def _related_boms(self):
        for bom_line in self:
            if not bom_line.product_id:
                bom_line.related_bom_ids = [(5, False, False)]
            else:
                bom_objs = self.env["mrp.bom"].search(
                    [
                        (
                            "product_tmpl_id",
                            "=",
                            bom_line.product_id.product_tmpl_id.id,
                        ),
                        ("type", "in", [bom_line.type, "subcontract", "phantom"]),
                        ("active", "=", True),
                    ]
                )
                if not bom_objs:
                    bom_line.related_bom_ids = [(5, False, False)]
                else:
                    bom_line.related_bom_ids = [(6, False, bom_objs.ids)]

    def openRelatedBoms(self):
        related_boms = self.get_related_boms()
        if not related_boms:
            raise UserError(_("There aren't related boms to this line."))
        ids_to_open = []
        for brws in related_boms:
            ids_to_open.append(brws.id)
        domain = [("id", "in", ids_to_open)]
        out_act_dict = {
            "name": _("B.o.M."),
            "view_type": "form",
            "res_model": "mrp.bom",
            "type": "ir.actions.act_window",
            "view_mode": "list,form",
        }
        if len(ids_to_open) == 1:
            out_act_dict["view_mode"] = "form"
            out_act_dict["res_id"] = ids_to_open[0]

        for line_brws in self:
            if line_brws.type == "normal":
                domain.append(("type", "in", ["normal", "subcontract", "phantom"]))
            elif line_brws.type == "ebom":
                domain.append(("type", "in", ["normal", "subcontract", "phantom"]))
                out_act_dict["view_ids"] = [
                    (5, 0, 0),
                    (
                        0,
                        0,
                        {
                            "view_mode": "list",
                            "view_id": self.env.ref("plm.plm_bom_list_view").id,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "view_mode": "form",
                            "view_id": self.env.ref("plm.plm_bom_form_view").id,
                        },
                    ),
                ]
            elif line_brws.type == "spbom":
                domain.append(("type", "in", ["normal", "subcontract", "phantom"]))
        out_act_dict["domain"] = domain
        return out_act_dict

    def openRelatedDocuments(self):
        domain = [("id", "in", self.related_document_ids.ids)]
        out_act_dict = {
            "name": _("Documents"),
            "res_model": "ir.attachment",
            "type": "ir.actions.act_window",
            "view_mode": "kanban,list,form",
            "views": [
                (self.env.ref("plm.document_kanban_view").id, "kanban"),
                (self.env.ref("plm.view_attachment_form_plm_hinerit").id, "form"),
                (self.env.ref("plm.ir_attachment_list").id, "list"),
            ],
            "domain": domain,
        }
        return out_act_dict

    def _related_doc_ids(self):
        for bom_line_brws in self:
            bom_line_brws.related_document_ids = (
                bom_line_brws.product_id.linkeddocuments
            )

    engineering_state = fields.Selection(
        related="product_id.engineering_state",
        string="Status",
        help="The status of the product in its LifeCycle.",
        store=False,
    )
    description = fields.Char(
        related="product_id.name", string="Description", store=False
    )
    weight_net = fields.Float(
        related="product_id.weight", string="Weight Net", store=False
    )
    create_date = fields.Datetime("Creation Date", readonly=True)
    source_id = fields.Many2one(
        "ir.attachment",
        "engineering_code",
        ondelete="no action",
        readonly=True,
        index=True,
        help="This is the document object that declares this BoM.",
    )
    plm_source = fields.Selection(
        [("api", "API")],
        string="Written by",
        readonly=True,
        copy=False,
        help="Set on a line written by the API configurator: the next save of "
        "the CAD document of this BoM takes it over, as one of its own lines.",
    )

    type = fields.Selection(related="bom_id.type", string="Line BoM Type")
    itemnum = fields.Integer(
        "CAD Item Position",
        help="This is the item reference position into the CAD document that declares this BoM.",
    )
    itemlbl = fields.Char("CAD Item Position Label", size=64)

    engineering_revision = fields.Integer(
        related="product_id.engineering_revision",
        string="Revision",
        help="The revision of the product.",
        store=False,
    )
    hasChildBoms = fields.Boolean(
        compute="_has_children_boms", string="Has Children Boms"
    )
    related_bom_ids = fields.One2many(
        compute="_related_boms",
        comodel_name="mrp.bom",
        string="Related BOMs",
        readonly=True,
    )
    related_document_ids = fields.One2many(
        compute="_related_doc_ids",
        comodel_name="ir.attachment",
        string="Related Documents",
    )
    cutted_type = fields.Selection(
        [("none", "None"), ("client", "Client"), ("server", "Server")],
        "Cutted Compute Type",
        default="none",
    )

    product_tag_ids = fields.Many2many(related="product_tmpl_id.product_tag_ids")

    product_tag_ids = fields.Many2many(related="product_tmpl_id.product_tag_ids")
    route_ids = fields.Many2many(related='product_tmpl_id.route_ids')
    has_vendor = fields.Boolean("Has Vendor", compute="_has_vendor", store=True)

    @api.depends("product_tmpl_id.seller_ids")
    def _has_vendor(self):
        for line in self:
            line.has_vendor = True if line.product_tmpl_id.seller_ids else False

    def go_to_product(self):
        return {
            "name": _("Product"),
            "res_model": "product.product",
            "res_id": self.product_id.id,
            "view_type": "form",
            "view_mode": "form",
            "type": "ir.actions.act_window",
            "domain": [("id", "in", self.product_id.ids)],
        }

    def plm_sanitize(self, vals):
        all_keys = self._fields
        if isinstance(vals, dict):
            valsKey = list(vals.keys())
            for k in valsKey:
                if k not in all_keys:
                    del vals[k]
            return vals
        else:
            out = []
            for k in vals:
                if k in all_keys:
                    out.append(k)
            return out
