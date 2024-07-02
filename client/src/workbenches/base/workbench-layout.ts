/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, nothing, SlotPresenceController } from "@glimmer/lit";
import styles from "./workbench-layout.styles";

@element
export class GlWorkbenchLayout extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _slots = new SlotPresenceController(this, "nav");

    override render() {
        const hasNav = this._slots.has("nav");

        const nav = hasNav ? html`<div part="nav"><slot name="nav"></slot></div>` : nothing;

        return html`<div part="header"><slot name="header"></slot></div>
            ${nav}
            <div part="main"><slot></slot></div>`;
    }
}
