import { registry } from "@web/core/registry";

const PAGE = ".o_plm_activity_overview";

registry.category("web_tour.tours").add("plm_bom_activity_overview_tour", {
    steps: () => [
        {
            content: "Open the Action menu of the product",
            trigger: ".o_form_view .o_cp_action_menus button[aria-label='Actions menu']",
            run: "click",
        },
        {
            content: "Open the Bom Activities Dashboard",
            trigger: ".o-dropdown-item:contains(Bom Activities Dashboard)",
            run: "click",
        },
        {
            content: "The part with an activity three levels down is shown",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2']`,
        },
        {
            content: "The done activity (archived) is counted",
            trigger: `${PAGE} .o_plm_ao_kpi_done:contains(1)`,
            run: "click",
        },
        {
            content: "And listed in Odoo's activity list",
            trigger: ".o_list_view .o_data_row:contains(Old check)",
        },
        {
            content: "Back to the page",
            trigger: ".o_breadcrumb .breadcrumb-item a:contains(Bom Activities Dashboard)",
            run: "click",
        },
        {
            content: "A part without activities is hidden",
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-PRT-1']))`,
        },
        {
            content: "Its activity is late: Odoo's clock is red",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2'] .o_plm_pa_schedule.text-danger`,
        },
        {
            content: "The other one is planned: green",
            trigger: `${PAGE} tr[data-code='BAT-PRT-3'] .o_plm_pa_schedule.text-success`,
        },
        {
            content: "Show the levels without activities too",
            trigger: `${PAGE} input.o_plm_ao_only_activities`,
            run: "click",
        },
        {
            content: "A part without activities has a grey clock",
            trigger: `${PAGE} tr[data-code='BAT-PRT-1'] .o_plm_pa_schedule.text-muted`,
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
            content: "The clock of the part opens Odoo's activity popover",
            trigger: `${PAGE} tr[data-code='BAT-PRT-3'] .o_plm_pa_schedule`,
            run: "click",
        },
        {
            content: "It lists the activity of the part",
            trigger: ".o-mail-ActivityListPopover .o-mail-ActivityListPopoverItem:contains(Top check)",
        },
        {
            content: "Schedule a new one",
            trigger: ".o-mail-ActivityListPopover button:contains(Schedule an activity)",
            run: "click",
        },
        {
            content: "The schedule wizard opens on the PLM activity type",
            trigger: ".modal .o_form_view .o_field_widget[name='activity_type_id'] .o_selection_badge.active:contains(Plm Activity)",
        },
        {
            content: "Close the wizard",
            trigger: ".modal .btn-close",
            run: "click",
        },
        {
            content: "One counter for each state that has activities",
            trigger: `${PAGE}:not(:has(.modal)) .o_plm_ao_kpi_exception:contains(1)`,
        },
        {
            trigger: `${PAGE} .o_plm_ao_kpi_late:contains(1)`,
        },
        {
            content: "No counter for a state without activities",
            trigger: `${PAGE} .o_plm_ao_summary:not(:has(.o_plm_ao_kpi_draft))`,
        },
        {
            content: "The in progress counter lists its activities",
            trigger: `${PAGE} .o_plm_ao_kpi_in_progress:contains(2)`,
            run: "click",
        },
        {
            content: "In Odoo's activity list",
            trigger: ".o_list_view .o_data_row:contains(Top check)",
        },
        {
            trigger: ".o_list_view .o_data_row:contains(Kit check)",
        },
        {
            content: "Back to the page",
            trigger: ".o_breadcrumb .breadcrumb-item a:contains(Bom Activities Dashboard)",
            run: "click",
        },
        {
            content: "The page is there again",
            trigger: `${PAGE} tr[data-code='BAT-PRT-2'] .o_plm_pa_schedule.text-danger`,
        },
        {
            content: "Only the kits",
            trigger: `${PAGE} select.o_plm_ao_bom_type`,
            run: "select phantom",
        },
        {
            content: "The kit is shown",
            trigger: `${PAGE} tr[data-code='BAT-KIT-1']`,
        },
        {
            content: "The normal bill is hidden",
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-PRT-2']))`,
        },
        {
            content: "The counters count the kit only",
            trigger: `${PAGE} .o_plm_ao_kpi_in_progress:contains(1)`,
        },
        {
            content: "The exception of the normal bill is no longer counted: its counter is gone",
            trigger: `${PAGE} .o_plm_ao_summary:not(:has(.o_plm_ao_kpi_exception))`,
        },
        {
            content: "Open the kit",
            trigger: `${PAGE} .o_plm_ao_bom`,
            run: "click",
        },
        {
            content: "Its form has the smart button BoM Activities",
            trigger: ".o_form_view .oe_stat_button[name='action_open_bom_activity_overview']",
            run: "click",
        },
        {
            content: "The page of that bill only, without the type selector",
            trigger: `${PAGE}:not(:has(select.o_plm_ao_bom_type)) tr[data-code='BAT-KIT-1']`,
        },
        {
            trigger: `${PAGE}:not(:has(tr[data-code='BAT-PRT-2']))`,
        },
    ],
});
