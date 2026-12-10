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
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("-standard", "odoo_plm_project")
class TestPlmProjectTimesheetMenu(TransactionCase):
    """My Timesheets is in the Project menu of the PLM, for the timesheet users,
    project users or not."""

    def test_my_timesheets_menu(self):
        menu = self.env.ref("plm_project_timesheet.plm_project_menu_my_timesheets")
        self.assertEqual(menu.parent_id, self.env.ref("plm_project.plm_project_menu"))
        self.assertEqual(menu.action, self.env.ref("hr_timesheet.act_hr_timesheet_line"))
        user = new_test_user(
            self.env,
            login="plm_project_timesheet_user",
            groups="base.group_user,plm.group_plm_integration_user,"
            "hr_timesheet.group_hr_timesheet_user",
        )
        visible = set(self.env["ir.ui.menu"].with_user(user).load_menus(False))
        self.assertIn(menu.id, visible)
        self.assertIn(menu.parent_id.id, visible)
        # without the project group, My Projects and My Tasks stay hidden
        for xmlid in (
            "plm_project.plm_project_menu_my_projects",
            "plm_project.plm_project_menu_my_tasks",
        ):
            self.assertNotIn(self.env.ref(xmlid).id, visible)
