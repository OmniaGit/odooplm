import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";
import { PlmBomTree, PlmBomTreeIndent, foldAllBomTree } from "@plm/js/bom_tree/bom_tree";
import { PlmProductActivities } from "./product_activities";

/** The icon (Material Symbols name of Odoo's oi font) of each PLM state on
 * its counter; a state added later without one here gets "circle". */
const STATE_ICONS = {
    draft: "edit",
    in_progress: "play_arrow",
    eco: "swap_horiz",
    exception: "warning",
    done: "check",
    cancel: "close",
};

/**
 * BoM Activity Overview: the bills of a product on all their levels, each
 * component with its PLM activities (PlmProductActivities). By default only the
 * branches leading to an activity are shown; the search keeps the codes and
 * names that contain the text, with their path and their whole sub-tree.
 */
export class BomActivityOverview extends Component {
    static template = "activity_validation.BomActivityOverview";
    static components = { Layout, PlmBomTree, PlmBomTreeIndent, PlmProductActivities };
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        const params = this.props.action.params || {};
        const context = this.props.action.context || {};
        this.resModel = params.res_model || context.active_model;
        this.resId = params.res_id || context.active_id;
        // folded: {path: true} of the closed levels
        this.state = proxy({
            data: null,
            onlyActivities: true,
            query: "",
            bomType: "",
            folded: {},
        });
        this.visibility = { key: null, rows: new Set(), matches: 0 };
        onWillStart(async () => {
            await this.load();
        });
    }

    async load() {
        if (this.resModel && this.resId) {
            this.state.data = await this.orm.call("plm.bom.activity.tree", "get_tree_data", [
                this.resModel,
                this.resId,
            ]);
            this.visibility.key = null;
        }
    }

    // ------------------------------------------------------------ data
    get root() {
        return this.state.data.root;
    }

    get nodes() {
        return [this.root];
    }

    get query() {
        return this.state.query.trim().toLowerCase();
    }

    *walk(node) {
        yield node;
        for (const child of node.children || []) {
            yield* this.walk(child);
        }
    }

    /** The types of the bills under the product: [{code, label}] */
    get bomTypes() {
        const types = new Map();
        for (const child of this.root.children) {
            if (child.bom_id && !types.has(child.bom_type_code)) {
                types.set(child.bom_type_code, child.bom_type);
            }
        }
        return [...types].map(([code, label]) => ({ code, label }));
    }

    /** A bill of the type selected, or any other row. */
    typeShown(node) {
        return !node.bom_id || !this.state.bomType || node.bom_type_code === this.state.bomType;
    }

    /** The product, then the bills of the type selected with all their levels. */
    *walkShown() {
        yield this.root;
        for (const child of this.root.children) {
            if (this.typeShown(child)) {
                yield* this.walk(child);
            }
        }
    }

    /** The activities of the bills shown, each once (a product can be in
     * several places). */
    get activities() {
        const byId = new Map();
        for (const node of this.walkShown()) {
            for (const activity of node.activities || []) {
                byId.set(activity.id, activity);
            }
        }
        return [...byId.values()];
    }

    /** The counters of the page: one for each PLM state of the selection, in
     * its order, then the late ones; a counter without activities is not
     * shown. Each one opens the list of what it counts. */
    get summary() {
        const all = this.activities;
        const items = this.state.data.states.map(([code, label]) => ({
            key: code,
            state: code,
            icon: STATE_ICONS[code] || "circle",
            activities: all.filter((a) => a.state === code),
            label,
        }));
        items.push({
            key: "late",
            state: "exception",
            icon: "notifications",
            activities: all.filter((a) => a.late),
            label: _t("Late"),
        });
        const shown = [];
        for (const item of items) {
            item.count = item.activities.length;
            item.title = _t("List the activities: %s", item.label);
            if (item.count) {
                shown.push(item);
            }
        }
        return shown;
    }

    // ------------------------------------------------------ visibility
    matches(node) {
        const query = this.query;
        return Boolean(
            query &&
                node.product_id &&
                ((node.code || "").toLowerCase().includes(query) ||
                    (node.name || "").toLowerCase().includes(query))
        );
    }

    /**
     * The rows to show, computed once for each filter: with "Only levels with
     * activities" a branch without activities is hidden; with a search a row
     * is shown when it matches, is under a match, or leads to one.
     */
    get visible() {
        const key = `${this.query}|${this.state.onlyActivities}|${this.state.bomType}`;
        if (this.visibility.key === key) {
            return this.visibility;
        }
        const rows = new Set();
        let matches = 0;
        const leadsToMatch = new Map();
        const deep = (node) => {
            let found = this.matches(node);
            if (found) {
                matches++;
            }
            for (const child of node.children || []) {
                if (this.typeShown(child)) {
                    found = deep(child) || found;
                }
            }
            leadsToMatch.set(node, found);
            return found;
        };
        if (this.query) {
            deep(this.root);
        }
        const mark = (node, inMatch) => {
            const scope = !this.query || inMatch || this.matches(node);
            for (const child of node.children || []) {
                if (
                    this.typeShown(child) &&
                    (!this.state.onlyActivities || child.has_activities) &&
                    (scope || leadsToMatch.get(child))
                ) {
                    rows.add(child);
                    mark(child, scope);
                }
            }
        };
        rows.add(this.root);
        mark(this.root, false);
        this.visibility = { key, rows, matches };
        return this.visibility;
    }

    isVisible(row) {
        return this.visible.rows.has(row);
    }

    get foundLabel() {
        const count = this.visible.matches;
        return count === 1 ? _t("1 code found") : _t("%s codes found", count);
    }

    get nothingFound() {
        return Boolean(this.query) && this.visible.matches === 0;
    }

    get noActivityShown() {
        const shownHasActivities =
            this.root.activities.length > 0 ||
            this.root.children.some((child) => this.typeShown(child) && child.has_activities);
        return !this.query && this.state.onlyActivities && !shownHasActivities;
    }

    // --------------------------------------------------------- actions
    onSearch(ev) {
        this.state.query = ev.target.value;
    }

    clearSearch() {
        this.state.query = "";
    }

    onBomType(ev) {
        this.state.bomType = ev.target.value;
    }

    foldAll(fold) {
        this.state.folded = fold
            ? foldAllBomTree(this.nodes, { isVisible: (row) => this.isVisible(row) })
            : {};
    }

    openProduct(node) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "product.product",
            res_id: node.product_id,
            views: [[false, "form"]],
        });
    }

    openBom(node) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            res_model: "mrp.bom",
            res_id: node.bom_id,
            views: [[false, "form"]],
        });
    }

    /** Odoo's activity list (the mail.activity list view, with the PLM state
     * of activity_validation) on the activities a counter counts. */
    openActivityList(item) {
        return this.actionService.doAction({
            type: "ir.actions.act_window",
            name: _t("Activities of %(code)s: %(label)s", {
                code: this.root.code,
                label: item.label,
            }),
            res_model: "mail.activity",
            domain: [["id", "in", item.activities.map((activity) => activity.id)]],
            // the done activities are archived
            context: { active_test: false },
            views: [
                [false, "list"],
                [false, "form"],
            ],
            target: "current",
        });
    }
}

registry.category("actions").add("plm_bom_activity_overview", BomActivityOverview);
