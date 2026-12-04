# -*- encoding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, Open Source Management Solution
#    Copyright (C) 2010-2021 OmniaSolutions (<https://www.omniasolutions.website>).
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
{
    "name": "Product Lifecycle Management",
    "version": "20.0.1.0.54",
    "author": "OmniaSolutions",
    "maintainer": "OmniaSolutions S.n.c di Boscolo Matteo & C",
    "website": "https://odooplm.omniasolutions.website",
    "support": "https://github.com/OmniaGit/odooplm/issues",
    "category": "Manufacturing/Product Lifecycle Management (PLM)",
    "live_test_url": "https://v19.odooplm.cloud",
    "sequence": 15,
    "license": "LGPL-3",
    "development_status": "Production/Stable",
    "contributors": [
        "Matteo Boscolo <matteo.boscolo@omniasolutions.eu>",
        "Daniel Smerghetto <daniel.smerghetto@omniasolutions.eu>",
        "Fabio Colognesi <fabio.colognesi@omniasolutions.eu>",
        "Jayraj Thakkar <jayraj.thakkar@omniasolutions.eu>",
        "Jose Luis S. A. <alagunasalahaddin@live.com>",
        "Michele Vallese <mvallese@omniasolutions.eu>",
        "Leonardo Cazziolati <leonardo.cazziolati@omniasolutions.eu>",
        "Kuldip Trapasiya <kuldip.trapasiya@aktivsoftware.com>",
        "OmniaSolutions <omniagit@omniasolutions.eu>",
        "Aadil Belim <aadil.belim@aktivsoftware.com>",
        "Maxime Chambreuil <mchambreuil@opensourceintegrators.com>",
    ],
    "summary": "PLM, PDM and engineering document management, integrated with the main CAD editors (SolidWorks, SolidEdge, Inventor, AutoCAD, ThinkDesign, FreeCAD, DraftSight)",
    "images": ["static/img/odoo_plm.png"],
    "depends": ["base", "board", "product", "mrp", "stock_account", "web_hierarchy"],
    "data": [
        "security/base_plm_security.xml",
        "report/product_report_document.xml",
        "report/bom_document.xml",
        "data/data.xml",
        "data/sequence.xml",
        "report/bom_structure_report_template.xml",
        "report/document_report_templates.xml",
        "report/product_report_templates.xml",
        "report/bom_structure.xml",
        "report/component_report.xml",
        "report/doc_2d_pdf.xml",
        "report/document_report.xml",
        "report/product_change_impact_template.xml",
        "report/attachment_change_impact_template.xml",
        "views/product_product_first.xml",
        # before the document views: their Import GLB button names its action
        "wizard/plm_glb_structure_import_view.xml",
        "views/ir_attachment_view.xml",
        "views/ir_attachment_relations.xml",
        "views/plm_dbthread.xml",
        "views/mrp_extension.xml",
        "views/plm_backupdoc_view.xml",
        "views/plm_checkout_view.xml",
        "views/plm_cad_view.xml",
        "views/res_config_settings.xml",
        "views/plm_description_view.xml",
        "views/plm_finishing_view.xml",
        "views/plm_treatment_view.xml",
        "views/plm_material_view.xml",
        "views/product_product.xml",
        "views/product_template.xml",
        "views/ir_config_parameter.xml",
        "views/ir_cron.xml",
        "views/plm_cad_open.xml",
        "views/plm_cad_open_bck.xml",
        "views/mail_activity_type.xml",
        "views/menu.xml",
        "views/plm_access_view.xml",
        "views/res_partner.xml",
        "views/product_category.xml",
        "views/plm_temporaty.xml",
        "views/mrp_production.xml",
        "wizard/plm_bom_report_wizard_view.xml",
        "views/templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "plm/static/src/css/component_kanban.css",
            "plm/static/src/css/color_fields_tree.css",
            "plm/static/src/css/document_obsoleted_stamp.css",
            "plm/static/src/js/mrp_bom_overview_line.js",
            "plm/static/src/xml/mrp_bom_overview_table_inherit.xml",
            "plm/static/src/js/product_image/product_image.js",
            "plm/static/src/js/product_image/product_image.xml",
            "plm/static/src/js/product_image/share_product_image.js",
            "plm/static/src/js/product_image/share_product_image.xml",
            "plm/static/src/js/many2one_widget/many2one_widget.js",
            "plm/static/src/js/many2one_widget/many2one_widget.xml",
            # multilevel BoM tree shared by the PLM pages
            "plm/static/src/js/bom_tree/bom_tree.js",
            "plm/static/src/js/bom_tree/bom_tree.xml",
            "plm/static/src/js/bom_tree/bom_tree.scss",
            "plm/static/src/js/x2many_open_form/x2many_open_form.js",
        ],
        "web.report_assets_common": [
            "plm/static/src/scss/document_bom.scss",
            "plm/static/src/css/component_kanban.css",
            "plm/static/src/css/color_fields_tree.css",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
}
