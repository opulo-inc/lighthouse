/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { HasSingleSelection, element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./dynamic-tabs.styles";

import "../miniscroll";

@element
export class GlDynamicTabs extends HasSingleSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`<gl-miniscroll part="scroller" horizontal>
            <div part="base">
                <slot></slot>
            </div>
        </gl-miniscroll>`;
    }
}
