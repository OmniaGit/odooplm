# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, Open Source Management Solution
#    Copyright (C) 2010-2021 OmniaSolutions (<http://www.omniasolutions.eu>).
#    $Id$
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as published by
#    the Free Software Foundation, either version 3 of the License, or
#    (at your option) any later version.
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
{
    "name": "PLM Web 3d Support",
    "version": "20.0.1.0.14",
    "author": "OmniaSolutions",
    "maintainer": "OmniaSolutions S.n.c di Boscolo Matteo & C",
    "website": "https://odooplm.omniasolutions.website",
    "support": "https://github.com/OmniaGit/odooplm/issues",
    "live_test_url": "https://v20.odooplm.cloud",
    "category": "Manufacturing/Product Lifecycle Management (PLM)",
    "sequence": 15,
    "license": "AGPL-3",
    "development_status": "Production/Stable",
    "contributors": [
        "Matteo Boscolo <matteo.boscolo@omniasolutions.eu>",
        "Jayraj Thakkar <jayraj.thakkar@omniasolutions.eu>",
        "Michele Vallese <mvallese@omniasolutions.eu>",
        "Kuldip Trapasiya <kuldip.trapasiya@aktivsoftware.com>",
        "Daniel Smerghetto <daniel.smerghetto@omniasolutions.eu>",
        "Maxime Chambreuil <mchambreuil@opensourceintegrators.com>",
    ],
    "summary": """
    This Module allows you to view 3D mode file and 2D documents in odoo.
    it allows to:
    * 3d viewer
    * 3d model viewer
    * cad viewer
    * 2d viewer
    * 2d drawing viewer
    Made using:
    * webgl
    * treejs

    Credits:
    * the 3D viewer backgrounds Studio, Studio Loft, Warm Studio, Machine Shop
      and Warehouse are HDRIs by Poly Haven (https://polyhaven.com), released
      under CC0 1.0: studio_small_09, photo_studio_loft_hall,
      brown_photostudio_02, machine_shop_02, empty_warehouse_01
    """,
    "images": ["static/src/img/web_3d.gif"],
    "depends": ["plm"],
    "data": [
        'security/ir.access.csv',
        'security/plm_web_3d_security.xml',
        "views/ir_attachment.xml",
        "views/web_template.xml",
        "views/plm_material.xml",
        "views/plm_web3d_background.xml",
        "data/plm_web3d_background.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "plm_web_3d/static/src/js/share/share_product_image_3d.js",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
