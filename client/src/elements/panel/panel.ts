/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { booleanAttribute, element, html } from "@glimmer/lit";
import styles from "./panel.styles";

@element
export class GlPanel extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @booleanAttribute()
    fitContent: boolean = false;

    override render() {
        return html`
            <div part="base">
                <div part="header"><slot name="header"></slot></div>
                <div part="body"><slot></slot></div>
            </div>
        `;
    }
}
