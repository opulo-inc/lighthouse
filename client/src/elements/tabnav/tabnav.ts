/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { paddingStyles, type Padding } from "@glimmer/design-tokens";
import { spacingStyles, type Spacing } from "@glimmer/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/elements/base";
import { HasSingleSelection, attribute, element, html } from "@glimmer/lit";

import "./tabnav-item";
import tabnavStyles from "./tabnav.styles";

@element
export class GlTabnav extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, paddingStyles, tabnavStyles];

    override role: string | null = "menu";

    @attribute()
    spacing: Spacing = "1";

    @attribute()
    padding: Padding = "2";

    override render() {
        return html`<div part="base"><slot></slot></div>`;
    }
}
