# -*- coding: utf-8 -*-
"""CAD Exchanger is gone (decided 2026-12-15): no format of it is left, its path
parameter neither, and the internal server of Odoo offers its own conversions,
one record for each start and end format (some CAD Exchanger records had taken
their xml ids)."""
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

#
# --test-tags=plm_automated_convertion_no_cad_exchanger
#

INTERNAL = {
    ".dxf": {".pdf", ".png", ".jpg", ".svg"},
    ".obj": {".pdf", ".png", ".jpg", ".svg"},
    ".stp": {".pdf", ".png", ".jpg", ".svg", ".stl", ".3mf", ".gltf", ".glb"},
    ".step": {".pdf", ".png", ".jpg", ".svg", ".stl", ".3mf", ".gltf", ".glb"},
    ".stl": {".pdf", ".png", ".jpg", ".svg", ".3mf"},
}


@tagged("-standard", "plm_automated_convertion_no_cad_exchanger")
class TestNoCadExchanger(TransactionCase):

    def test_no_cad_exchanger_format_is_left(self):
        formats = self.env["plm.convert.format"].with_context(active_test=False)
        self.assertFalse(formats.search([("cad_name", "=", "CadExcange")]))

    def test_no_cad_exchanger_parameter_is_left(self):
        parameters = self.env["ir.config_parameter"].sudo()
        self.assertFalse(parameters.search([("key", "=", "Cad Excange Cli")]))
        self.assertFalse(self.env.ref("plm_automated_convertion.odoo_cadexcange", raise_if_not_found=False))

    def test_the_internal_server_offers_its_conversions(self):
        server = self.env.ref("plm_automated_convertion.odoo_local_server")
        offered = {}
        for record in server.available_format.filtered("available"):
            offered.setdefault(record.start_format, []).append(record.end_format)
        for start, ends in INTERNAL.items():
            self.assertEqual(set(offered.get(start, [])), ends, start)
            self.assertEqual(len(offered[start]), len(ends), "one record per conversion of %s" % start)

    def test_step_to_glb_is_the_internal_one(self):
        record = self.env.ref("plm_automated_convertion.update_stp_preview_glb")
        self.assertEqual((record.cad_name, record.start_format, record.end_format, record.available),
                         ("Odoo", ".stp", ".glb", True))
        record = self.env.ref("plm_automated_convertion.update_stp_preview_gltf")
        self.assertEqual((record.cad_name, record.start_format, record.end_format),
                         ("Odoo", ".stp", ".gltf"))
