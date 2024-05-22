/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, element, html, nothing } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import sidenavHeaderStyles from "./sidenav-header.styles";

@element
export class GlSidenavHeader extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, sidenavHeaderStyles];

    @attribute()
    icon: string | undefined;

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "heading");
        if (!this.hasAttribute("slot")) {
            this.slot = "descendant";
        }
    }

    protected override render() {
        const icon = this.icon ? html`<gl-icon>${this.icon}</gl-icon>` : nothing;

        return html`<div>${icon}<slot></slot></div>`;
    }
}
