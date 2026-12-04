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
"""Browser check of the widget PlmShareProductImage on the lines of an order,
used by the modules that put it on their order lines (sale, purchase)."""


def share_widget_check_code(cell, expect_3d):
    """The JavaScript that checks the product cell of the order lines: the
    image of the first product, the folder of the second (no image), one PDF
    button, one 3D button only with plm_web_3d, and that a click on the image
    opens nothing and does not put the line in edition."""
    return """
      (async () => {
        const waitFor = async (selector) => {
            for (let i = 0; i < 100; i++) {
                const node = document.querySelector(selector);
                if (node) {
                    return node;
                }
                await new Promise((resolve) => setTimeout(resolve, 100));
            }
            throw new Error("not found: " + selector);
        };
        const cell = "%(cell)s .plm_m2o_avatar";
        const image = await waitFor(cell + " img");
        await waitFor(cell + " [data-icon='folder']");
        await waitFor(cell + " .o_plm_share_pdf");
        await new Promise((resolve) => setTimeout(resolve, 300));
        if (document.querySelectorAll(cell + " .o_plm_share_pdf").length !== 1) {
            throw new Error("one PDF button only, on the product that has it");
        }
        const count3d = document.querySelectorAll(cell + " .o_plm_share_web3d").length;
        if (count3d !== %(count_3d)s) {
            throw new Error("3D buttons: " + count3d);
        }
        image.click();
        await new Promise((resolve) => setTimeout(resolve, 300));
        if (document.querySelector(".modal")) {
            throw new Error("a dialog opened");
        }
        if (document.querySelector(".o_selected_row")) {
            throw new Error("the click put the line in edition");
        }
        console.log("test successful");
      })().catch((error) => console.error(error.message));
    """ % {"cell": cell, "count_3d": 1 if expect_3d else 0}
