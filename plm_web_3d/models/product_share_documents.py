##############################################################################
#
#    OmniaSolutions, Your own solutions
#    Copyright (C) 2010 OmniaSolutions (<https://www.omniasolutions.website>). All Rights Reserved
#    $Id$
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
"""The 3D web models among the documents a product shares outside engineering
(see plm/models/product_share_documents.py): the widget PlmShareProductImage
gets its 3D button from here."""
import os

from odoo import _, models
from odoo.exceptions import UserError

from odoo.addons.plm.models.ir_attachment_relations import SUPPORT_LINK_KINDS
from odoo.addons.plm.models.product_share_documents import relative_url

# 3D formats the web viewer shows (a STEP is converted to 3MF the first time
# it is opened); 2D formats (DXF, SVG) are left out
WEB3D_EXTENSIONS = (".3mf", ".gltf", ".glb", ".fbx", ".obj", ".wrl", ".stl", ".stp", ".step")


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_share_web3d_documents(self):
        """The 3D web models that may be shared: support files only
        (conversions, 3D web models), never the native CAD files."""
        if not self.env.user.has_group("plm.group_plm_view_user"):
            # the 3D web viewer refuses the users without PLM view access
            return self.env["ir.attachment"]
        return self.linkeddocuments.filtered(
            lambda document: os.path.splitext(document.name or "")[1].lower()
            in WEB3D_EXTENSIONS
            and any(
                relation.link_kind in SUPPORT_LINK_KINDS
                for relation in document.parent_relation_ids
            )
        )

    def _plm_share_documents(self):
        result = super()._plm_share_documents()
        result["web3d"] = self._plm_share_web3d_documents()
        return result

    def _plm_share_document_action(self, kind, document):
        if kind != "web3d":
            return super()._plm_share_document_action(kind, document)
        # sudo (from action_plm_share_open): the 3MF of a STEP is created the
        # first time, whoever opens it
        action = document.show_releted_3d()
        if not action or not action.get("url"):
            raise UserError(_("No 3D web model can be shown for %s.", document.name))
        return {
            "type": "ir.actions.act_url",
            "url": relative_url(action["url"]),
            "target": "new",
        }
