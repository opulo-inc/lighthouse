/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, element, html } from "@glimmer/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./dynamic-tabs.styles";

import "../miniscroll";
import "./dynamic-tab";
import type { GlDynamicTab, InternalTabCloseEvent } from "./dynamic-tab";

export class TabCloseEvent extends Event {
    constructor(
        public readonly tab: GlDynamicTab,
        public readonly next: GlDynamicTab | null,
    ) {
        super("--tab-close", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

export class TabChangeEvent extends Event {
    constructor(public readonly tab: GlDynamicTab | null) {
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

    override render() {
        return html`<gl-miniscroll part="scroller" horizontal watch-subtree>
            <div part="base" @--internal-tab-close=${this._handleTabClose}>
                <slot></slot>
            </div>
        </gl-miniscroll>`;
    }

    private _tabByValue(value: string): GlDynamicTab | null {
        return (this.items.find((t) => t.value == value) as GlDynamicTab) ?? null;
    }

    private _handleTabClose(e: InternalTabCloseEvent) {
        e.stopPropagation();

        const tab = this._tabByValue(e.value);

        if (!tab) {
            return;
        }

        const next = tab.previousElementSibling as GlDynamicTab | null;

        this.dispatchEvent(new TabCloseEvent(tab, next));
    }

    override selectedCallback(): void {
        const tab = this.selectedItem as GlDynamicTab;
        tab?.scrollIntoView();
        this.dispatchEvent(new TabChangeEvent(tab));
    }
}
