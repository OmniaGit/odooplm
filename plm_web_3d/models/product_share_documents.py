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
"""The 3D web model among the documents a product shares outside engineering
(see plm/models/product_share_documents.py): the widget PlmShareProductImage
gets its 3D button from here."""
import os

from odoo import _, models

# formats of the 3D web model opened, the first found wins
WEB3D_PRIORITY = (".glb", ".3mf", ".obj", ".stl")


def _extension(document):
    return os.path.splitext(document.name or "")[1].lower()


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_share_kinds(self):
        return ["web3d"] + super()._plm_share_kinds()

    def _plm_share_document(self, kind):
        if kind != "web3d":
            return super()._plm_share_document(kind)
        # the first by WEB3D_PRIORITY (then the oldest) among the linked
        # documents and their Web3DTree children, which is where the CAD
        # client and the GLB structure import put the .glb. Only web formats
        # are candidates, so never a native CAD file; read as the user, as
        # the viewer reads it, so a file the viewer would refuse is not offered
        documents = self.mapped("linkeddocuments")
        # the relations are read in sudo: only the ids of the children
        children = (
            self.env["ir.attachment.relation"]
            .sudo()
            .search([("parent_id", "in", documents.ids), ("link_kind", "=", "Web3DTree")])
            .child_id
        )
        candidates = self.env["ir.attachment"].search(
            [("id", "in", (documents.ids + children.ids)), ("is_plm", "=", True)]
        )
        candidates = self._plm_share_candidates(
            kind, candidates.filtered(lambda doc: _extension(doc) in WEB3D_PRIORITY)
        )
        return candidates.sorted(
            lambda doc: (WEB3D_PRIORITY.index(_extension(doc)), doc.id)
        )[:1]

    def _plm_share_url(self, kind, document):
        if kind == "web3d":
            return document.get_url_for_3dWebModel()
        return super()._plm_share_url(kind, document)

    def _plm_share_missing_message(self, kind):
        if kind == "web3d":
            return _("No 3D model is available for this product.")
        return super()._plm_share_missing_message(kind)
