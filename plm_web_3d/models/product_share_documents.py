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

# formats of the 3D web model shown, the first found wins
WEB3D_PRIORITY = (".3mf", ".obj", ".stl")


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _plm_share_kinds(self):
        return ["web3d"] + super()._plm_share_kinds()

    def _plm_share_linked_documents(self):
        """The documents of the products and the 3D web files of those
        documents (Web3DTree children), read under sudo: only to choose."""
        documents = self.sudo().linkeddocuments
        web_files = (
            self.env["ir.attachment.relation"]
            .sudo()
            .search(
                [
                    ("parent_id", "in", documents.ids),
                    ("link_kind", "=", "Web3DTree"),
                ]
            )
            .child_id
        )
        return documents | web_files

    def _plm_share_document(self, kind):
        if kind != "web3d":
            return super()._plm_share_document(kind)
        # the first by WEB3D_PRIORITY (the latest one when several share the
        # format); a native CAD file is never one of them
        candidates = self._plm_share_readable(
            self._plm_share_linked_documents().filtered(
                lambda doc: os.path.splitext(doc.name or "")[1].lower() in WEB3D_PRIORITY
            )
        )
        candidates = self._plm_share_candidates(kind, candidates)
        for extension in WEB3D_PRIORITY:
            found = candidates.filtered(
                lambda doc: os.path.splitext(doc.name or "")[1].lower() == extension
            )
            if found:
                return found.sorted("id", reverse=True)[:1]
        return self.env["ir.attachment"]

    def _plm_share_url(self, kind, document):
        if kind == "web3d":
            return document.get_url_for_3dWebModel()
        return super()._plm_share_url(kind, document)

    def _plm_share_missing_message(self, kind):
        if kind == "web3d":
            return _("This product has no 3D model to show.")
        return super()._plm_share_missing_message(kind)
