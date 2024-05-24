/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsSelectable, element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import menuItemStyles from "./menu-item.styles";

@element
export class GlMenuItem extends IsSelectable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, menuItemStyles];

    override role: string | null = "menuitem";

    override render() {
        return html`<slot></slot>`;
    }
}
