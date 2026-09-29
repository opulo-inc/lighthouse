/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html } from "@glimmer/lit";
import styles from "./workbench-header.styles";

@element
export class GlWorkbenchHeader extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override render() {
        return html`
            <div part="base">
                <div part="title">
                    <gl-button variant="primary" link inert>
                        <slot name="title">Workbench</slot>
                    </gl-button>
                </div>
                <div part="tabs">
                    <slot name="tabs"></slot>
                </div>
                <div class="spacer"></div>
                <gl-button-group part="actions" spacing="2">
                    <slot name="actions"></slot>
                </gl-button-group>
            </div>
        `;
    }
}
