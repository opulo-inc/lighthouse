/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { attribute, booleanAttribute, css, element, html } from "@glimmer/base/lit";
import type { SemanticColorName } from "@glimmer/ui/design-tokens";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../button";
import "../icon";
import "./menu";

@element
export class GlDropdownMenu extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                --border-radius-left: var(--gl-button-radius);
                --border-radius-right: var(--gl-button-radius);
            }

            gl-button {
                --border-radius-left: inherit;
                --border-radius-right: inherit;
            }
        `,
    ];

    @attribute()
    variant: SemanticColorName = "primary";

    @booleanAttribute()
    quiet: boolean = false;

    @booleanAttribute()
    disabled: boolean = false;

    override render() {
        return html`
            <gl-button
                part="button"
                id="dropdown-toggle"
                popovertarget="dropdown-menu"
                dropdown
                variant=${this.variant}
                ?quiet=${this.quiet}
                ?disabled=${this.disabled}></gl-button>
            <gl-popover part="dropdown" id="dropdown-menu" anchor="dropdown-toggle" placement="bottom-end" distance="4">
                <slot></slot>
            </gl-popover>
        `;
    }
}
