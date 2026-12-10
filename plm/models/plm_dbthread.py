# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, ERP-PLM-CAD Open Source Solutions
#    Copyright (C) 2011-2019 https://OmniaSolutions.website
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
#    along with this prograIf not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
"""
Created on Sep 7, 2019

@author: mboscolo
"""
import logging
from odoo import models, fields, api


class PlmDbthread(models.Model):
    _name = "plm.dbthread"
    _description = "Db Thread Saving Model"

    documement_name_version = fields.Char(
        string="Document name and version", readonly=True, index=True
    )
    threadCode = fields.Char(
        "Thread Code assigned automatically", readonly=True, index=True
    )
    done = fields.Boolean("This thread is done ?", readonly=True, index=True)
    error_message = fields.Char("Error message", readonly=True)

    @api.model
    def getNewThreadTransaction(self, list_doc):
        """
        Create all the transaction objects
        """
        threadCode = self.env.get("ir.sequence").next_by_code("plm.dbthread.progress")
        for docDict in list_doc[0]:
            name = docDict.get("engineering_code")
            if name:
                key = "%s_%s" % (
                    docDict.get("engineering_code"),
                    docDict.get("engineering_revision", 0),
                )
                if key:
                    self.create(
                        {"documement_name_version": key, "threadCode": threadCode}
                    )
        return threadCode

    @api.model
    def cleadUpPrevious(self, document_key, plm_dbthread_id):
        """Close the saves of the document still open before plm_dbthread_id.

        They were overtaken by a later save of the same document.
        """
        closing = self.browse(plm_dbthread_id)
        for previous in self.search(
            [
                ("id", "<", plm_dbthread_id),
                ("documement_name_version", "=", document_key),
                ("done", "=", False),
            ]
        ):
            previous.done = True
            previous.error_message = (
                "Automatically closed by thread %s" % closing.threadCode
            )

    @api.model
    def notifieDoneToDbThread(self, clientArgs):
        document_key, dbThread, clientException = clientArgs[0]
        for plm_dbthread_id in self.search(
            [
                ("documement_name_version", "=", document_key),
                ("threadCode", "=", dbThread),
                ("done", "=", False),
            ]
        ):
            plm_dbthread_id.done = True
            if clientException:
                plm_dbthread_id.error_message = clientException
            self.cleadUpPrevious(document_key, plm_dbthread_id.id)
            return True
        logging.warning(f"Try to update {clientArgs[0]} but not found in the db")
        return False

    @api.model
    def freezeDbThread(self, clientArgs):
        dbThread, error = clientArgs[0]
        for plm_dbthread_id in self.search(
            [("threadCode", "=", dbThread), ("done", "=", False)]
        ):
            plm_dbthread_id.done = True
            plm_dbthread_id.error_message = error
        return True

    @api.model
    def getErrorMissingDocument(self, clientArgs):
        out = []
        threadCode = clientArgs[0]
        for plm_dbthread_id in self.search(
            [
                ("threadCode", "=", threadCode),
                ("done", "=", True),
                ("error_message", "!=", False),
            ]
        ):
            out.append(plm_dbthread_id.documement_name_version)
        return out

    def get_last_dbthread(self, document_key):
        """The last save of the document: the one created last.

        Not the one written last: closing a save also closes the older ones
        still open (cleadUpPrevious) in the same transaction, so they share
        its write_date and could be taken for the last one.
        """
        return self.search(
            [("documement_name_version", "=", document_key)], order="id desc", limit=1
        )

    def write(self, vals):
        res = super().write(vals)
        if "done" in vals or "error_message" in vals:
            self._refresh_document_errors()
        return res

    def _refresh_document_errors(self):
        """Store again has_error on the documents these saves belong to.

        has_error is stored and computed on the file, which the client uploads
        before it says how the save ended: without this the result of a save
        never reaches the document.
        """
        keys = set(self.mapped("documement_name_version")) - {False, ""}
        if not keys:
            return
        codes = {key.rsplit("_", 1)[0] for key in keys}
        documents = (
            self.env["ir.attachment"]
            .sudo()
            .search([("engineering_code", "in", list(codes))])
            .filtered(
                lambda d: f"{d.engineering_code}_{d.engineering_revision}" in keys
            )
        )
        documents._store_saving_error()
