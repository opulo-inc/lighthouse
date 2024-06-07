/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import styles from "./workbench-header.styles";

@element
export class GlWorkbenchHeader extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`
            <div part="base">
                <div part="title">
                    <slot name="title">Workbench</slot>
                </div>
                <div part="tabs"></div>
                <div class="spacer"></div>
                <div part="actions">
                    <slot name="actions"></slot>
                </div>
            </div>
        `;
    }
}
