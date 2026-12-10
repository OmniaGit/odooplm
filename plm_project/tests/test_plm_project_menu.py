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
class TestPlmProjectMenu(TransactionCase):
    """The PLM menu has a Project entry with My Projects and My Tasks, shown to
    the users of the project app only."""

    def _visible(self, user):
        """The menus the web client gets for the user."""
        return set(self.env["ir.ui.menu"].with_user(user).load_menus(False))

    def test_menu_structure(self):
        menu = self.env.ref("plm_project.plm_project_menu")
        self.assertEqual(menu.parent_id, self.env.ref("plm.plm_menu"))
        my_projects = self.env.ref("plm_project.plm_project_menu_my_projects")
        my_tasks = self.env.ref("plm_project.plm_project_menu_my_tasks")
        self.assertEqual(my_projects.parent_id, menu)
        self.assertEqual(my_tasks.parent_id, menu)
        self.assertEqual(
            my_projects.action, self.env.ref("plm_project.plm_project_action_my_projects")
        )
        self.assertEqual(my_tasks.action, self.env.ref("project.action_view_my_task"))

    def test_my_projects_action(self):
        action = self.env.ref("plm_project.plm_project_action_my_projects")
        self.assertEqual(action.res_model, "project.project")
        self.assertIn("search_default_own_projects", action.context)

    def test_menu_visibility(self):
        menus = (
            self.env.ref("plm_project.plm_project_menu")
            | self.env.ref("plm_project.plm_project_menu_my_projects")
            | self.env.ref("plm_project.plm_project_menu_my_tasks")
        )
        project_user = new_test_user(
            self.env,
            login="plm_project_menu_user",
            groups="base.group_user,plm.group_plm_integration_user,"
            "project.group_project_user",
        )
        self.assertLessEqual(set(menus.ids), self._visible(project_user))
        plm_only_user = new_test_user(
            self.env,
            login="plm_project_menu_plm_only",
            groups="base.group_user,plm.group_plm_integration_user",
        )
        self.assertFalse(set(menus.ids) & self._visible(plm_only_user))
