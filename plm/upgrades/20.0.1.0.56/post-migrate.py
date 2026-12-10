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
"""has_error of every PLM document set again from its last save.

has_error was computed only when the file was written, which the CAD client
does before it says how the save ended, and the last save was taken by
write_date, which an older save closed in the same transaction shares. So a
document could show a save error its last save did not have, or none for a
last save that failed. The last save is now the plm.dbthread created last,
and has_error follows it when a save is closed.

Written in SQL, as the module does: has_error is no change of the document
and its write_date must not move.
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute(
        """
        WITH last_save AS (
            SELECT DISTINCT ON (documement_name_version)
                   documement_name_version AS document_key,
                   COALESCE(done, FALSE)
                       AND COALESCE(error_message, '') <> '' AS failed
              FROM plm_dbthread
             ORDER BY documement_name_version, id DESC
        ), expected AS (
            SELECT a.id, COALESCE(l.failed, FALSE) AS has_error
              FROM ir_attachment a
              LEFT JOIN last_save l
                ON l.document_key = a.engineering_code || '_' || a.engineering_revision
             WHERE a.engineering_code IS NOT NULL
        )
        UPDATE ir_attachment a
           SET has_error = e.has_error
          FROM expected e
         WHERE a.id = e.id
           AND a.has_error IS DISTINCT FROM e.has_error
        """
    )
    _logger.info("has_error set again on %d documents", cr.rowcount)
