# -*- coding: utf-8 -*-
##############################################################################
#
#    OmniaSolutions, ERP-PLM-CAD Open Source Solutions
#    Copyright (C) 2011-2026 https://OmniaSolutions.website
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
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
    "name": "PLM Project Timesheet",
    "version": "20.0.1.0.0",
    "author": "OmniaSolutions",
    "maintainer": "OmniaSolutions S.n.c di Boscolo Matteo & C",
    "website": "https://odooplm.omniasolutions.website",
    "support": "https://github.com/OmniaGit/odooplm/issues",
    "category": "Manufacturing/Product Lifecycle Management (PLM)",
    "sequence": 15,
    "license": "AGPL-3",
    "contributors": [
        "Matteo Boscolo <matteo.boscolo@omniasolutions.eu>",
    ],
    "summary": "My Timesheets in the Project menu of the PLM",
    "description": """
        Bridge between plm_project and hr_timesheet, installed by itself
        when both are: adds My Timesheets to the Project menu of the PLM,
        beside My Projects and My Tasks, so the user has the overview of
        their design work in one place.
        """,
    "depends": ["plm_project", "hr_timesheet"],
    "data": [
        "views/menu.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": True,
}
