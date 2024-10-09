/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, element, html, nothing } from "@glimmer/lit";
import { GlTab } from "../tab-group";
import styles from "./tabnav-item.styles";

@element
export class GlTabnavItem extends GlTab {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    icon?: string;

    override render() {
        const iconPart = this.icon
            ? html`<gl-icon part="icon" emphasis="low" optical-size="s">${this.icon}</gl-icon>`
            : nothing;
        return html` ${iconPart}
            <div part="label">
                <slot></slot>
            </div>`;
    }
}
