/** @odoo-module **/

import { Component, useRef } from "@odoo/owl";
import { ActivityListPopover } from "@mail/core/web/activity_list_popover";
import { _t } from "@web/core/l10n/translation";
import { usePopover } from "@web/core/popover/popover_hook";

/** text cut around the first occurrence of query: [{text, match}] */
export function highlightParts(text, query) {
    const value = text || "";
    const index = query ? value.toLowerCase().indexOf(query) : -1;
    if (index < 0) {
        return [{ text: value, match: false }];
    }
    return [
        { text: value.slice(0, index), match: false },
        { text: value.slice(index, index + query.length), match: true },
        { text: value.slice(index + query.length), match: false },
    ].filter((part) => part.text);
}

/**
 * A product of a bill with its PLM activities: code, revision and name, and
 * Odoo's activity clock coloured as in the kanban views (late, today,
 * planned, none), which opens Odoo's activity popover on the product.
 *
 * node: {product_id, code, revision, name, activities: [{id, date_deadline,
 * late, active}]}; the done ones (archived) go in the "Done" part of the
 * popover.
 */
export class PlmProductActivities extends Component {
    static template = "activity_validation.PlmProductActivities";
    static props = {
        node: Object,
        today: { type: String, optional: true },
        query: { type: String, optional: true },
        onOpenProduct: { type: Function, optional: true },
        activityTypeId: { type: Number, optional: true },
        onActivityChanged: { type: Function, optional: true },
    };
    static defaultProps = { query: "" };

    setup() {
        this.scheduleRef = useRef("schedule");
        this.popover = usePopover(ActivityListPopover, { position: "bottom-start" });
    }

    get activities() {
        return this.props.node.activities || [];
    }

    /** The activities not archived yet (a done one is archived): the ones
     * Odoo's clock counts. */
    get openActivities() {
        return this.activities.filter((activity) => activity.active);
    }

    /** The colours of Odoo's ActivityButton (mail): late, today, planned. */
    get clockClass() {
        const activities = this.openActivities;
        if (!activities.length) {
            return "text-muted";
        }
        if (activities.some((activity) => activity.late)) {
            return "text-danger";
        }
        if (activities.some((activity) => activity.date_deadline === this.props.today)) {
            return "text-warning";
        }
        return "text-success";
    }

    get clockTitle() {
        const count = this.openActivities.length;
        if (count) {
            return count === 1 ? _t("1 activity") : _t("%s activities", count);
        }
        const done = this.activities.length;
        if (done) {
            return _t("%s done", done);
        }
        return _t("Schedule an activity");
    }

    /** Odoo's activity popover (the one of the kanban views) on this product:
     * its activities, mark done, edit, and "Schedule an activity". */
    onClickSchedule() {
        if (this.popover.isOpen) {
            this.popover.close();
            return;
        }
        this.popover.open(this.scheduleRef.el, {
            activityIds: this.activities.map((activity) => activity.id),
            defaultActivityTypeId: this.props.activityTypeId,
            resModel: "product.product",
            resId: this.props.node.product_id,
            onActivityChanged: () => {
                this.popover.close();
                if (this.props.onActivityChanged) {
                    this.props.onActivityChanged();
                }
            },
        });
    }

    parts(text) {
        return highlightParts(text, this.props.query);
    }
}
