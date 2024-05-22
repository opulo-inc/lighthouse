/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { customElement, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import sidenavDividerStyles from "./sidenav-divider.styles";

@customElement("gl-sidenav-divider")
export class GlSidenavDivider extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, sidenavDividerStyles];

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "separator");
        if (!this.hasAttribute("slot")) {
            this.slot = "descendant";
        }
    }

    protected override render() {
        return html``;
    }
}
