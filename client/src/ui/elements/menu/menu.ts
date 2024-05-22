/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsAnchorLike, attribute, booleanAttribute, css, element, html } from "@glimmer/base/lit";
import { HasSingleOrMultiSelection } from "@glimmer/base/lit/selectable";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/ui/internals";
import menuStyles from "./menu.styles";

@element
export class GlMenu extends HasSingleOrMultiSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, menuStyles];

    @booleanAttribute()
    striped: boolean = false;

    @booleanAttribute()
    hoverable: boolean = false;

    @attribute()
    spacing: Spacing = "1";

    override render() {
        return html`<slot></slot>`;
    }
}

@element
export class GlMenuItem extends IsAnchorLike(GlimmerElement) {
    static override styles = [
        css`
            :host {
                display: block;
                padding-block: var(--spacing);
                padding-inline: var(--spacing);
                user-select: none;
            }

            :host(:not([disabled]):hover) {
                color: red;
                cursor: pointer;
            }
            :host([selected]) {
                color: cyan;
            }
        `,
    ];

    @booleanAttribute()
    public selected: boolean = false;

    @attribute()
    public value: string = "";

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menuitem");
    }

    override render() {
        return html`<slot></slot>`;
    }
}
