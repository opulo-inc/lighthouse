/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./title-bar.styles";

@element
export class GlTitleBar extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    icon: string = "flare";

    override render() {
        return html`<div part="title">
                <gl-icon>${this.icon}</gl-icon>
                <slot name="title"></slot>
            </div>
            <div class="spacer"></div>
            <slot name="start"></slot>
            <slot name="center"></slot>
            <div class="spacer"></div>
            <slot></slot>`;
    }
}
