/** @odoo-module **/

import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";

/** The PLM states of an activity, most urgent first, with their icon. */
export const ACTIVITY_STATES = [
    { state: "exception", icon: "fa-bolt" },
    { state: "in_progress", icon: "fa-play" },
    { state: "eco", icon: "fa-exchange" },
    { state: "draft", icon: "fa-pencil" },
    { state: "done", icon: "fa-check" },
    { state: "cancel", icon: "fa-times" },
];
const ICONS = Object.fromEntries(ACTIVITY_STATES.map((item) => [item.state, item.icon]));

/** The most urgent state among the activities. */
export function topActivityState(activities) {
    const item = ACTIVITY_STATES.find(({ state }) =>
        activities.some((activity) => activity.state === state)
    );
    return item ? item.state : "draft";
}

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
 * A product of a bill with its PLM activities: code, revision and name, the
 * number of its activities in the colour of the most urgent one, and on click
 * the list of them, each with its state.
 *
 * node: {code, revision, name, activities: [{id, summary, note, state,
 * date_deadline, late, creator, assigned}]}
 */
export class PlmProductActivities extends Component {
    static template = "activity_validation.PlmProductActivities";
    static props = {
        node: Object,
        states: Object,
        open: { type: Boolean, optional: true },
        query: { type: String, optional: true },
        onToggle: { type: Function, optional: true },
        onOpenProduct: { type: Function, optional: true },
        onOpenActivity: { type: Function, optional: true },
    };
    static defaultProps = { open: false, query: "" };

    get activities() {
        return this.props.node.activities || [];
    }

    get topState() {
        return topActivityState(this.activities);
    }

    get hasLate() {
        return this.activities.some((activity) => activity.late);
    }

    get countTitle() {
        return this.props.open ? _t("Hide the activities") : _t("Show the activities");
    }

    icon(state) {
        return ICONS[state] || "fa-circle-o";
    }

    stateLabel(state) {
        return this.props.states[state] || state;
    }

    parts(text) {
        return highlightParts(text, this.props.query);
    }

    formatDate(date) {
        return date ? date.split("-").reverse().join("/") : "";
    }
}
