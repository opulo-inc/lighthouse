/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, customElement, html, property } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import { paddingStyles, type Padding } from "@glimmer/ui/internals/padding";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";
import sidenavStyles from "./sidenav.styles";

@customElement("gl-sidenav")
export class GlSidenav extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, paddingStyles, sidenavStyles];

    @property({ type: String, reflect: true })
    spacing: Spacing = "3xs";

    @property({ type: String, reflect: true })
    padding: Padding = "s 2xs";

    override render() {
        return html`<slot name="descendant"></slot>`;
    }
}
