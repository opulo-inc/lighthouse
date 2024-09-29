/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, booleanAttribute, css, element, html } from "@glimmer/lit";
import { type IHasSingleSelection } from "@glimmer/lit/selectable";
import { GlimmerElement } from "../base";

@element
export class GlTabGroup extends GlimmerElement {
    static override styles = [
        css`
            :host {
                display: contents;
            }
        `,
    ];

    public get tablist() {
        return this.querySelector<Element & IHasSingleSelection>("[role=tablist], [role=listbox]");
    }

    public get panels() {
        return this.querySelectorAll<GlTabPanel>("[role=tabpanel]");
    }

    override connectedCallback(): void {
        super.connectedCallback();
        void this.updateComplete.then(() => {
            const { tablist } = this;
            if (!tablist) {
                console.warn("view group without tablist", this);
                return;
            }

            this._apply();

            this.listen(tablist, "change", () => {
                this._apply();
            });
        });
    }

    private _apply() {
        const { tablist, panels } = this;
        if (!tablist || !panels) {
            return;
        }

        const selected = tablist.selected ?? panels[0]?.name;

        for (const panel of panels) {
            panel.active = panel.name === selected;
        }
    }

    override render() {
        return html`<slot></slot>`;
    }
}

@element
export class GlTabPanel extends GlimmerElement {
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

    @attribute() name: string = "";
    @booleanAttribute() active: boolean = false;

    override render() {
        return html`<slot></slot>`;
    }
}
