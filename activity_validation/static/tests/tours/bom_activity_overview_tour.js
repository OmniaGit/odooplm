/** @odoo-module **/

import { registry } from "@web/core/registry";

const PAGE = ".o_plm_activity_overview";

registry.category("web_tour.tours").add("plm_bom_activity_overview_tour", {
    steps: () => [
        {
            content: "Open the Action menu of the product",
            trigger: ".o_form_view .o_cp_action_menus i.fa-cog",
            run: "click",
        },
        {
            content: "Open the BoM Activity Overview",
            trigger: ".o-dropdown-item:contains(BoM Activity Overview)",
            run: "click",
        },
        {
            content: "The part with an activity three levels down is shown",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2']`,
        },
        {
            content: "A part without activities is hidden",
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-PRT-1']))`,
        },
        {
            content: "Its count is a late exception",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2'] .o_plm_pa_count.o_plm_state_exception .o_plm_pa_late_dot`,
            run: "click",
        },
        {
            content: "Its activity is listed with its state",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2'] .o_plm_pa_activity_exception .o_plm_pa_state:contains(Exception)`,
        },
        {
            content: "Show the levels without activities too",
            trigger: `${PAGE} input.o_plm_ao_only_activities`,
            run: "click",
        },
        {
            trigger: `${PAGE} tr[data-code='BAT-PRT-1']`,
        },
        {
            content: "Fold the first sub-assembly",
            trigger: `${PAGE} tr[data-code='BAT-SUB-1'] .o_plm_fold`,
            run: "click",
        },
        {
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-SUB-2']))`,
        },
        {
            content: "Search a description",
            trigger: `${PAGE} input.o_plm_ao_search_input`,
            run: "edit Part 2",
        },
        {
            content: "The match is found even inside the folded level, its path is kept",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2'] mark:contains(Part 2)`,
        },
        {
            trigger: `${PAGE} tr[data-code='BAT-SUB-1']`,
        },
        {
            content: "What does not match is hidden",
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-PRT-3']))`,
        },
        {
            content: "Clear the search",
            trigger: `${PAGE} .o_plm_ao_clear`,
            run: "click",
        },
        {
            content: "The fold is back",
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-SUB-2']))`,
        },
        {
            content: "Open the activity of the other part",
            trigger: `${PAGE} tr[data-code='BAT-PRT-3'] .o_plm_pa_count`,
            run: "click",
        },
        {
            trigger: `${PAGE} tr[data-code='BAT-PRT-3'] .o_plm_pa_activity a:contains(Top check)`,
            run: "click",
        },
        {
            content: "It opens in its form",
            trigger: ".modal .o_form_view .o_field_widget[name='summary']",
        },
    ],
});
