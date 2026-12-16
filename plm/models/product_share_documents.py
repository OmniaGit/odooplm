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
"""Documents of a product shared outside engineering (sales, purchases).

The widget PlmShareProductImage shows, next to the image of a product, one
button per kind of document the product shares: here the PDF of a drawing;
other modules add their kinds (plm_web_3d adds the 3D web model). The server
chooses one document per kind, never a native CAD file.
"""
from urllib.parse import urlsplit

from odoo import _, fields, models
from odoo.exceptions import UserError


def _image_unique(record):
    """The write date of the record when it has an image, False otherwise."""
    if record.with_context(bin_size=True).image_128:
        return fields.Datetime.to_string(record.write_date)
    return False


def relative_url(url):
    """The url without its host, so it opens on the server the user is on."""
    parts = urlsplit(url)
    return parts.path + ("?" + parts.query if parts.query else "")


class ProductProduct(models.Model):
    _inherit = "product.product"

    # these methods work on several products: the variants of one template

    def _plm_share_kinds(self):
        """The kinds of document shared, in the order of their buttons.
        A module adds its kind by extending this method and the ones below."""
        return ["pdf"]

    def _plm_share_readable(self, documents):
        """The documents the user reads as themselves, as the viewer and the
        printout routes do: a button the route would refuse is not shown."""
        if not documents:
            return documents
        return self.env["ir.attachment"].search(
            [("id", "in", documents.ids), ("is_plm", "=", True)]
        )

    def _plm_share_candidates(self, kind, documents):
        """The documents of that kind these products may share, before one is
        chosen; a module narrows them by extending this method
        (plm_purchase_widget: the workflow state of the purchase setting)."""
        return documents

    def _plm_share_document(self, kind):
        """The document of that kind these products share, one at most."""
        if kind == "pdf":
            # a drawing with its PDF, the same condition as the portal
            # (res.users._plm_portal_document_policy); the first one
            policy = self.env["res.users"]._plm_portal_document_policy
            drawings = self.sudo().linkeddocuments.filtered(lambda doc: "pdf" in policy(doc))
            drawings = self._plm_share_candidates(kind, self._plm_share_readable(drawings))
            return drawings.sorted("id")[:1]
        return self.env["ir.attachment"]

    def _plm_share_document_name(self, kind, document):
        document = document.sudo()
        if kind == "pdf":
            return document.printout_name or document.name
        return document.name

    def _plm_share_url(self, kind, document):
        """The url that opens the document of that kind, False if none."""
        if kind == "pdf":
            return document.getPrintoutUrl()
        return False

    def _plm_share_missing_message(self, kind):
        if kind == "pdf":
            return _("This product has no PDF to show.")
        return _("This product has no document of this kind to show.")

    def _plm_share_documents_info(self):
        """The shared documents of these products, by kind: {"id", "name"}
        or False."""
        info = {}
        for kind in self._plm_share_kinds():
            document = self._plm_share_document(kind)
            info[kind] = (
                {"id": document.id, "name": self._plm_share_document_name(kind, document)}
                if document
                else False
            )
        return info

    def _plm_share_open(self, kind):
        if kind not in self._plm_share_kinds():
            raise UserError(_("This document cannot be opened from here."))
        document = self._plm_share_document(kind)
        url = self._plm_share_url(kind, document) if document else False
        if not url:
            raise UserError(self._plm_share_missing_message(kind))
        return {"type": "ir.actions.act_url", "url": relative_url(url), "target": "new"}

    def get_plm_share_documents(self):
        """What the widget shows for the product: the image and one document
        per kind."""
        self.ensure_one()
        return {"unique": _image_unique(self), **self._plm_share_documents_info()}

    def action_plm_share_open(self, kind):
        self.ensure_one()
        return self._plm_share_open(kind)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    # the documents are linked to the variants (linkeddocuments of the
    # template is related to product_variant_ids); the image is the template's

    def get_plm_share_documents(self):
        self.ensure_one()
        return {
            "unique": _image_unique(self),
            **self.product_variant_ids._plm_share_documents_info(),
        }

    def action_plm_share_open(self, kind):
        self.ensure_one()
        return self.product_variant_ids._plm_share_open(kind)
