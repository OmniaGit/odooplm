# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, ERP-PLM-CAD Open Source Solutions
#    Copyright (C) 2011-2026 https://OmniaSolutions.website
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Lesser General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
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
"""FreeCAD's documents (.fcstd) are 3D documents.

ir.attachment.document_type is computed from the file's extension and the
lists in the system parameters file_exte_type_rel_2D, _3D and _PR. .fcstd was
in none of them, so a FreeCAD document was "other". The check-in sorts the
documents it offers into 2D and 3D (pre_check_in_recursive_all), so a FreeCAD
document never appeared in the check-in form of CoreBomClient (2026-11-27).

The lists are noupdate data (views/ir_config_parameter.xml): a database keeps
the ones it was installed with, and an administrator may have changed them.
This script adds .fcstd to the 3D list when it is not there, and leaves the
rest of the list as it is. The FreeCAD documents already saved get their type
computed again.

A FreeCAD file holds a model or a drawing under the same extension: by the
extension alone a FreeCAD drawing is a 3D document too. Telling them apart
needs the type the CAD client knows; until then, 3D is the one that lets them
be checked in.
"""
import logging

from odoo import SUPERUSER_ID, api
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)

KEY = 'file_exte_type_rel_3D'
EXTENSION = '.fcstd'


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    params = env['ir.config_parameter'].sudo()
    raw = params.get_str(KEY)
    extensions = list(safe_eval(raw)) if raw else []
    if EXTENSION not in [str(extension).lower() for extension in extensions]:
        extensions.append(EXTENSION)
        params.set_str(KEY, repr(extensions))
        _logger.info("%s added to %s", EXTENSION, KEY)
    documents = env['ir.attachment'].search([('name', '=ilike', '%' + EXTENSION)])
    documents._compute_document_type()
    documents.flush_recordset(['document_type'])
    _logger.info("document type computed again for %d FreeCAD documents", len(documents))
