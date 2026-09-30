/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, element, html } from "@glimmer/lit";
import styles from "./title-bar.styles";

@element
export class GlTitleBar extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    icon: string = "flare";

    override render() {
        return html`<div part="title">
                <gl-icon>${this.icon}</gl-icon>
                <slot name="title">Lighthouse</slot>
            </div>
            <div class="spacer"></div>
            <slot name="start"></slot>
            <slot name="center"></slot>
            <div class="spacer"></div>
            <slot></slot>
            <slot name="end"></slot>`;
    }
}
