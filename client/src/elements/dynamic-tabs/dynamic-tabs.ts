/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { HasSingleSelection, element, html } from "@glimmer/lit";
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
                <slot @slotchange=${this._handleSlotChange}></slot>
            </div>
        </gl-miniscroll>`;
    }

    private _handleTabClose(e: InternalTabCloseEvent) {
        e.stopPropagation();

        const tab = (this.items.find((t) => t.value == e.value) as GlDynamicTab) ?? null;

        if (!tab) {
            return;
        }

        const next = tab.previousElementSibling as GlDynamicTab | null;

        this.dispatchEvent(new TabCloseEvent(tab, next));
    }

    private async _scrollCurrentIntoView() {
        await this.updateComplete;
        window.requestAnimationFrame(() => {
            this.selectedItem?.scrollIntoView({ inline: "end", block: "end" });
        });
    }

    private _handleSlotChange(e: Event) {
        void this._scrollCurrentIntoView();
    }

    override selectedCallback(): void {
        const tab = this.selectedItem as GlDynamicTab;
        this.dispatchEvent(new TabChangeEvent(tab));
        void this._scrollCurrentIntoView();
    }
}
