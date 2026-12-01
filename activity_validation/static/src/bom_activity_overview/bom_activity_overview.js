/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { PlmBomTree, PlmBomTreeIndent, foldAllBomTree } from "@plm/js/bom_tree/bom_tree";
import { PlmProductActivities } from "./product_activities";

const CLOSED_STATES = ["done", "cancel"];

/**
 * BoM Activity Overview: the bills of a product on all their levels, each
 * component with its PLM activities (PlmProductActivities). By default only the
 * branches leading to an activity are shown; the search keeps the codes and
 * names that contain the text, with their path and their whole sub-tree.
 */
export class BomActivityOverview extends Component {
    static template = "activity_validation.BomActivityOverview";
    static components = { Layout, PlmBomTree, PlmBomTreeIndent, PlmProductActivities };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.actionService = useService("action");
        const params = this.props.action.params || {};
        const context = this.props.action.context || {};
        this.resModel = params.res_model || context.active_model;
        this.resId = params.res_id || context.active_id;
        // folded: {path: true} of the closed levels; open: {node key: true}
        // of the codes whose activities are listed
        this.state = useState({
            data: null,
            onlyActivities: true,
            query: "",
            folded: {},
            open: {},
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

    /** The activities of the tree, each once (a product can be in several
     * places). */
    get activities() {
        const byId = new Map();
        for (const node of this.walk(this.root)) {
            for (const activity of node.activities || []) {
                byId.set(activity.id, activity);
            }
        }
        return [...byId.values()];
    }

    get summary() {
        const activities = this.activities;
        return [
            {
                key: "open",
                state: "in_progress",
                icon: "fa-play",
                count: activities.filter((a) => !CLOSED_STATES.includes(a.state)).length,
                label: _t("open"),
            },
            {
                key: "late",
                state: "exception",
                icon: "fa-bell",
                count: activities.filter((a) => a.late).length,
                label: _t("late"),
            },
            {
                key: "exception",
                state: "exception",
                icon: "fa-bolt",
                count: activities.filter((a) => a.state === "exception").length,
                label: _t("in exception"),
            },
            {
                key: "done",
                state: "done",
                icon: "fa-check",
                count: activities.filter((a) => a.state === "done").length,
                label: _t("done"),
            },
        ];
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
        const key = `${this.query}|${this.state.onlyActivities}`;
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
                found = deep(child) || found;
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
        return (
            !this.query && this.state.onlyActivities && !this.root.has_activities
        );
    }

    // --------------------------------------------------------- actions
    onSearch(ev) {
        this.state.query = ev.target.value;
    }

    clearSearch() {
        this.state.query = "";
    }

    foldAll(fold) {
        this.state.folded = fold
            ? foldAllBomTree(this.nodes, { isVisible: (row) => this.isVisible(row) })
            : {};
    }

    toggleActivities(node) {
        this.state.open[node.key] = !this.state.open[node.key];
    }

    /** Lists the activities of every code that has some, or hides them all
     * when they are all listed already. */
    toggleAllActivities() {
        const nodes = [...this.walk(this.root)].filter(
            (node) => node.activities && node.activities.length
        );
        const show = nodes.some((node) => !this.state.open[node.key]);
        const open = {};
        if (show) {
            for (const node of nodes) {
                open[node.key] = true;
            }
        }
        this.state.open = open;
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

    /** The activity in its form, where its state changes; the page reloads
     * when the dialog closes. */
    openActivity(activity) {
        return this.actionService.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "mail.activity",
                res_id: activity.id,
                views: [[false, "form"]],
                target: "new",
            },
            { onClose: () => this.load() }
        );
    }
}

registry.category("actions").add("plm_bom_activity_overview", BomActivityOverview);
