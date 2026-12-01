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
from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def action_open_bom_activity_overview(self):
        return self.env["plm.bom.activity.tree"].action_open(self[:1])


class ProductTemplate(models.Model):
    _inherit = "product.template"

    def action_open_bom_activity_overview(self):
        return self.env["plm.bom.activity.tree"].action_open(self[:1])


class MrpBom(models.Model):
    _inherit = "mrp.bom"

    def action_open_bom_activity_overview(self):
        return self.env["plm.bom.activity.tree"].action_open(self[:1])
