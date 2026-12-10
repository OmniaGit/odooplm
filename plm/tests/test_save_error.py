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
from odoo.tests import tagged
from odoo.tests.common import TransactionCase

from odoo.addons.plm.tests.entity_creator import PlmEntityCreator

#
# --test-tags=odoo_plm_save_error
#


@tagged("-standard", "odoo_plm", "odoo_plm_save_error")
class PlmSaveError(TransactionCase, PlmEntityCreator):
    """has_error says whether the last save of the document failed."""

    def setUp(self):
        super().setUp()
        self.dbthread = self.env["plm.dbthread"]
        self.document = self.create_document("save_error.prt", "SAVE-ERR-001", "3d")
        self.key = "SAVE-ERR-001_%s" % self.document.engineering_revision

    def _start_save(self):
        """A CAD save starting, as the client does: one thread per document."""
        return self.dbthread.getNewThreadTransaction(
            [[{"engineering_code": "SAVE-ERR-001",
               "engineering_revision": self.document.engineering_revision}]]
        )

    def _upload(self):
        """The client uploads the file before it says how the save ended."""
        self.document.write({"raw": self.document.raw})
        self.document.flush_recordset()

    def _end_save(self, thread_code, error=False):
        self.dbthread.notifieDoneToDbThread([(self.key, thread_code, error)])

    def test_error_after_upload_is_shown(self):
        thread_code = self._start_save()
        self._upload()
        self.assertFalse(self.document.has_error)
        self._end_save(thread_code, "the CAD crashed")
        self.assertTrue(self.document.has_error)
        self.assertEqual(self.document.getLastError(), "the CAD crashed")

    def test_good_save_clears_the_error(self):
        thread_code = self._start_save()
        self._end_save(thread_code, "the CAD crashed")
        self.assertTrue(self.document.has_error)
        # the next save does not upload the file (unchanged) and ends well
        thread_code = self._start_save()
        self._end_save(thread_code)
        self.assertFalse(self.document.has_error)

    def test_frozen_save_is_shown(self):
        thread_code = self._start_save()
        self.dbthread.freezeDbThread([(thread_code, "frozen")])
        self.assertTrue(self.document.has_error)

    def test_older_save_closed_in_the_same_transaction_is_not_the_last(self):
        """An older save left open is closed with a message by the next one,
        in the same transaction: it shares its write_date and is no error of
        the last save."""
        older = self._start_save()
        newer = self._start_save()
        self._end_save(newer)
        closed = self.dbthread.search(
            [("threadCode", "=", older), ("documement_name_version", "=", self.key)]
        )
        self.assertTrue(closed.done)
        self.assertEqual(closed.error_message, "Automatically closed by thread %s" % newer)
        self.assertEqual(self.dbthread.get_last_dbthread(self.key).threadCode, newer)
        self.assertFalse(self.document.has_error)
        self.assertTrue(self.document.is_last_save_ok())

    def test_write_date_does_not_move(self):
        self.env.flush_all()
        self.env.cr.execute(
            "UPDATE ir_attachment SET write_date = '2020-01-01' WHERE id = %s",
            (self.document.id,),
        )
        self.document.invalidate_recordset()
        thread_code = self._start_save()
        self._end_save(thread_code, "the CAD crashed")
        self.env.flush_all()
        self.document.invalidate_recordset()
        self.assertTrue(self.document.has_error)
        self.assertEqual(str(self.document.write_date), "2020-01-01 00:00:00")
