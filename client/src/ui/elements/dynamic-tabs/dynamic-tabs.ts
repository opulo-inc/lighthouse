/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, element, html, property } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./dynamic-tabs.styles";

import "../miniscroll";
import "./dynamic-tab";
import type { InternalTabCloseEvent } from "./dynamic-tab";

export type DynamicTab = {
    value: string;
    text?: string;
    icon?: string;
    modified?: boolean;
};

export class TabCloseEvent extends Event {
    constructor(
        public readonly tab: DynamicTab,
        public readonly remove: () => void,
    ) {
        super("--tab-close", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

@element
export class GlDynamicTabs extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @property({ type: Array })
    tabs: DynamicTab[] = [];

    override render() {
        const tabs = this.tabs.map(
            (t) =>
                html`<gl-dynamic-tab value=${t.value} ?icon=${t.icon} ?modified=${t.modified}
                    >${t.text ?? t.value}</gl-dynamic-tab
                >`,
        );
        return html`<gl-miniscroll part="scroller" horizontal watch-subtree>
            <div part="base" @--internal-tab-close=${this._handleTabClose}>${tabs}</div>
        </gl-miniscroll>`;
    }

    private _handleTabClose(e: InternalTabCloseEvent) {
        e.stopPropagation();

        const tab = this.tabs.find((t) => t.value == e.value);

        if (!tab) {
            return;
        }

        const remove = () => {
            this.tabs = this.tabs.filter((t) => t !== tab);
        };

        // Dispatch a new event, which allows this element's parent/host to cancel
        // a tab being closed and use the remove() method to trigger removal later.
        const shouldClose = this.dispatchEvent(new TabCloseEvent(tab, remove));

        if (shouldClose) {
            remove();
        }
    }
}
