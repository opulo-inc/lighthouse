/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, attribute, element, html } from "@glimmer/base/lit";
import { paddingStyles, spacingStyles, type Padding, type Spacing } from "@glimmer/ui/design-tokens";
import { GlimmerElement } from "@glimmer/ui/internals";
import sidenavStyles from "./sidenav.styles";

@element
export class GlSidenav extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, paddingStyles, sidenavStyles];

    @attribute()
    spacing: Spacing = "1";

    @attribute()
    padding: Padding = "3 2";

    override render() {
        return html`<slot name="descendant"></slot>`;
    }
}
