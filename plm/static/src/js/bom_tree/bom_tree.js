/** @odoo-module **/

import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

/**
 * Walk a multilevel bill of material the way PlmBomTree shows it, calling
 * callback(line) for every row shown, parents before their children.
 *
 * line = {row, path, depth, trail, foldable, folded}
 * - path: the indexes from the top ("0.2.1"), counted over all the children,
 *   so a fold stays on its row when a filter hides some of its brothers;
 * - trail: for every level above the row, true when more rows follow at that
 *   level, so the tree can draw its branches.
 *
 * options:
 * - childrenKey: where a row keeps its children (default "children");
 * - isVisible(row): false hides the row and all its sub-tree;
 * - folded: {path: true} of the folded rows; without it nothing is folded.
 */
export function walkBomTree(nodes, options, callback) {
    const childrenKey = options.childrenKey || "children";
    const isVisible = options.isVisible || (() => true);
    const folded = options.folded || {};
    const visit = (rows, depth, parentPath, trail) => {
        const shown = [];
        (rows || []).forEach((row, index) => {
            if (isVisible(row)) {
                shown.push({ row, path: `${parentPath}${index}` });
            }
        });
        shown.forEach(({ row, path }, position) => {
            const lineTrail = [...trail, position < shown.length - 1];
            const children = (row[childrenKey] || []).filter((child) => isVisible(child));
            const foldable = children.length > 0;
            const isFolded = foldable && Boolean(folded[path]);
            callback({ row, path, depth, trail: lineTrail, foldable, folded: isFolded });
            if (foldable && !isFolded) {
                visit(row[childrenKey], depth + 1, `${path}.`, lineTrail);
            }
        });
    };
    visit(nodes, 0, "", []);
}

/** The folds that close every level that has something under it. */
export function foldAllBomTree(nodes, options) {
    const folded = {};
    walkBomTree(nodes, { ...options, folded: {} }, (line) => {
        if (line.foldable) {
            folded[line.path] = true;
        }
    });
    return folded;
}

/**
 * The branches of a row and its fold button: put it at the start of the cell
 * that carries the tree.
 */
export class PlmBomTreeIndent extends Component {
    static template = "plm.PlmBomTreeIndent";
    static props = {
        line: Object,
        toggle: Function,
    };

    get title() {
        return this.props.line.folded ? _t("Unfold") : _t("Fold");
    }

    /** One guide for every level under the first: the rows of the first
     * level are not joined, a single root does not hang from anything. */
    get guides() {
        const trail = this.props.line.trail.slice(1);
        return trail.map((more, index) => {
            if (index < trail.length - 1) {
                return more ? "o_plm_bom_tree_line" : "";
            }
            return more ? "o_plm_bom_tree_tee" : "o_plm_bom_tree_end";
        });
    }
}

/**
 * Foldable multilevel bill of material table, shared by every PLM page that
 * shows a bill on all its levels.
 *
 * The caller owns the folds (props.folded, a reactive {path: true}) so its own
 * buttons can open or close every level, and draws the cells of each row in
 * the "row" slot, which gets the line and its toggle.
 */
export class PlmBomTree extends Component {
    static template = "plm.PlmBomTree";
    static components = { PlmBomTreeIndent };
    static props = {
        nodes: Array,
        folded: Object,
        childrenKey: { type: String, optional: true },
        isVisible: { type: Function, optional: true },
        ignoreFolds: { type: Boolean, optional: true },
        rowClass: { type: Function, optional: true },
        rowCode: { type: Function, optional: true },
        tableClass: { type: String, optional: true },
        slots: Object,
    };
    static defaultProps = {
        childrenKey: "children",
        ignoreFolds: false,
        tableClass: "",
    };

    get lines() {
        const lines = [];
        walkBomTree(
            this.props.nodes,
            {
                childrenKey: this.props.childrenKey,
                isVisible: this.props.isVisible,
                folded: this.props.ignoreFolds ? {} : this.props.folded,
            },
            (line) => lines.push(line)
        );
        return lines;
    }

    toggle(path) {
        this.props.folded[path] = !this.props.folded[path];
    }
}
