/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Implements headless tab functionality.
 *
 * References:
 * - https://www.w3.org/WAI/ARIA/apg/patterns/tabs/
 * - https://www.w3.org/WAI/ARIA/apg/patterns/tabs/examples/tabs-automatic/
 * - https://headlessui.com/v1/vue/tabs
 */

import {
    attribute,
    booleanAttribute,
    css,
    element,
    HasSingleSelection,
    html,
    IsSelectable,
    type PropertyValueMap,
} from "@glimmer/lit";
import { GlimmerElement } from "../base";

class _Headless extends GlimmerElement {
    static override styles = [
        css`
            :host {
                display: contents;
            }
        `,
    ];
    override render() {
        return html`<slot></slot>`;
    }
}

@element
export class GlTabGroup extends HasSingleSelection(_Headless, { role: "generic", itemRole: "tab" }) {
    static override styles = [
        css`
            :host {
                display: contents;
            }
        `,
    ];

    public get tabList() {
        return this.querySelector<Element>("[role=tablist]");
    }

    public get tabs() {
        return this.querySelectorAll<Element>("[role=tab]");
    }

    public get tabPanels() {
        return this.querySelectorAll<GlTabPanel>("[role=tabpanel]");
    }

    override connectedCallback(): void {
        super.connectedCallback();

        this.listen("change", () => {
            this._apply();
        });

        void this.updateComplete.then(() => {
            this._apply();
        });
    }

    private _apply() {
        const { tabPanels } = this;

        if (!tabPanels) {
            return;
        }

        const selected = this.selectedItem?.value ?? tabPanels[0]?.name;

        for (const panel of tabPanels) {
            panel.active = panel.name === selected;
        }
    }

    override render() {
        return html`<slot></slot>`;
    }
}

@element
export class GlTabList extends _Headless {
    override role: string = "tablist";
}

@element
export class GlTab extends IsSelectable(_Headless) {
    override role: string = "tab";
}

@element
export class GlTabPanels extends _Headless {
    override role: string = "group";
}

@element
export class GlTabPanel extends _Headless {
    static override styles = [
        css`
            :host {
                display: none;
                visibility: hidden;
            }
            :host([active]) {
                display: contents;
                visibility: visible;
            }
        `,
    ];

    override role: string = "tabpanel";

    @attribute()
    public name: string = "";

    @booleanAttribute()
    public active: boolean = false;

    protected override updated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        this.setAttribute("aria-current", this.active ? "true" : "false");
    }
}
