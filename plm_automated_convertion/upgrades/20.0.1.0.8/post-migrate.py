# -*- coding: utf-8 -*-
"""CAD Exchanger is no longer used (decided 2026-12-15).

Its formats (cad_name CadExcange) are gone from data/data.xml and its path
parameter (Cad Excange Cli) with them. The update would delete the formats left
behind, but not a queue row still pointing at one (the conversion rule of the
queue is required), and not the parameter, which was loaded noupdate. So here:

- the queue rows of a CAD Exchanger format are deleted: no server makes them;
- the CAD Exchanger formats are deleted, with their xml ids;
- the parameter Cad Excange Cli is deleted, with its xml id.

Some CAD Exchanger records had taken the xml id of an internal format
(update_stp_preview_gltf, update_dxf_preview_pdf, ...): those records are not
deleted here, the data file loaded before this script has already turned them
back into the internal format.
"""
import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    env = api.Environment(cr, SUPERUSER_ID, {})
    formats = env["plm.convert.format"].with_context(active_test=False).search(
        [("cad_name", "=", "CadExcange")]
    )
    rows = env["plm.convert.stack"].with_context(active_test=False).search(
        [("convrsion_rule", "in", formats.ids)]
    )
    _logger.info(
        "CAD Exchanger removed: %s queue rows and %s formats deleted",
        len(rows),
        len(formats),
    )
    rows.unlink()
    env["ir.model.data"].search(
        [("model", "=", "plm.convert.format"), ("res_id", "in", formats.ids)]
    ).unlink()
    formats.unlink()
    parameters = env["ir.config_parameter"].sudo().search([("key", "=", "Cad Excange Cli")])
    env["ir.model.data"].search(
        [("model", "=", "ir.config_parameter"), ("res_id", "in", parameters.ids)]
    ).unlink()
    parameters.unlink()
