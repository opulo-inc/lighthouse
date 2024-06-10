/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, element, html, property } from "@glimmer/lit";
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
    selected?: boolean;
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

export class TabChangeEvent extends Event {
    constructor(public readonly tab: DynamicTab | null) {
        super("--tab-change", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--tab-close": TabCloseEvent;
        "--tab-change": TabChangeEvent;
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
                html`<gl-dynamic-tab value=${t.value} ?icon=${t.icon} ?modified=${t.modified} ?selected=${t.selected}
                    >${t.text ?? t.value}</gl-dynamic-tab
                >`,
        );
        return html`<gl-miniscroll part="scroller" horizontal watch-subtree>
            <div part="base" @--internal-tab-close=${this._handleTabClose}>${tabs}</div>
        </gl-miniscroll>`;
    }

    private _tabByValue(value: string): DynamicTab | null {
        return this.tabs.find((t) => t.value == value) ?? null;
    }

    private _handleTabClose(e: InternalTabCloseEvent) {
        e.stopPropagation();

        const tab = this._tabByValue(e.value);

        if (!tab) {
            return;
        }

        const remove = () => {
            const wasActive = this.selected == tab.value;
            let nextActive = -1;

            if (wasActive) {
                nextActive = this.tabs.indexOf(tab) - 1;
            }

            this.tabs = this.tabs.filter((t) => t !== tab);

            if (wasActive) {
                this.selected = this.tabs[nextActive]?.value ?? null;
                this.selectedCallback();
            }
        };

        // Dispatch a new event, which allows this element's parent/host to cancel
        // a tab being closed and use the remove() method to trigger removal later.
        const shouldClose = this.dispatchEvent(new TabCloseEvent(tab, remove));

        if (shouldClose) {
            remove();
        }
    }

    override selectedCallback(): void {
        const tab = this.selected ? this._tabByValue(this.selected) : null;
        this.dispatchEvent(new TabChangeEvent(tab));
    }
}
