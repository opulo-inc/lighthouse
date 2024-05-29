/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, element, html, type PropertyValueMap } from "@glimmer/base/lit";
import { HasSingleOrMultiSelection } from "@glimmer/base/lit/selectable";
import { paddingStyles, type Padding } from "@glimmer/ui/design-tokens";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/ui/internals";
import "./menu-item";
import { GlMenuItem } from "./menu-item";
import menuStyles from "./menu.styles";

@element
export class GlMenu extends HasSingleOrMultiSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, paddingStyles, menuStyles];

    override role: string | null = "menu";

    @attribute()
    spacing: Spacing = "1";

    @attribute()
    padding: Padding = "2";

    override render() {
        return html`<slot></slot>`;
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        super.firstUpdated(_changedProperties);
        // Assign this element to the submenu slot if its a direct child of a <gl-menu-item>
        if (this.parentElement instanceof GlMenuItem && !this.slot) {
            this.slot = "submenu";
            this.parentElement.requestUpdate();
        }
    }
}
