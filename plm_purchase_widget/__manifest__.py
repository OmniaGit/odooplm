##############################################################################
#
#    OmniaSolutions, Open Source Management Solution
#    Copyright (C) 2010-2026 OmniaSolutions (<https://www.omniasolutions.website>). All Rights Reserved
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
{
    "name": "PLM Purchase Widget",
    "version": "18.0.1.1.0",
    "author": "OmniaSolutions",
    "website": "https://github.com/OmniaGit/odooplm",
    "category": "Manufacturing/Product Lifecycle Management (PLM)",
    "sequence": 15,
    "license": "AGPL-3",
    "summary": "Product image, PDF and 3D model in the purchase order lines",
    "description": """
        The product of the purchase order line shows its image (zoom on
        hover) and the buttons of the documents it shares (widget
        PlmShareProductImage of plm): PDF (the printout of its drawings) and,
        with plm_web_3d, 3D (the 3D web model of its support files). The
        native CAD files are never shown nor downloadable from there.
        A setting of the PLM settings (Purchase) chooses the workflow state
        from which the documents are shown: draft (all), confirmed or released.
        """,
    "depends": ["plm", "purchase"],
    "data": [
        "views/purchase_order.xml",
        "views/res_config_settings.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "plm_purchase_widget/static/src/js/purchase_product_field.js",
            "plm_purchase_widget/static/src/xml/purchase_product_field.xml",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
