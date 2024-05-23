/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../button";
import "../miniscroll";
import styles from "./activity-bar.styles";

@element
export class GlActivityBar extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`<gl-miniscroll>
            <div class="base">
                <slot></slot>
                <div class="separator"></div>
                <slot name="end"></slot>
            </div>
        </gl-miniscroll>`;
    }
}
