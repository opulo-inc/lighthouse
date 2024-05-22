/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsAnchorLike, css, customElement, html, property } from "@glimmer/base/lit";
import { HasSingleOrMultiSelection } from "@glimmer/base/lit/selectable";
import { spacingStyles, type Spacing } from "@glimmer/ui/design-tokens/spacing";
import { GlimmerElement } from "@glimmer/ui/internals";
import menuStyles from "./menu.styles";

@customElement("gl-menu")
export class GlMenu extends HasSingleOrMultiSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, menuStyles];

    @property({ type: Boolean })
    striped: boolean = false;

    @property({ type: Boolean })
    hoverable: boolean = false;

    @property({ type: String, reflect: true })
    spacing: Spacing = "1";

    override render() {
        return html`<slot></slot>`;
    }
}

@customElement("gl-menu-item")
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

    @property({ type: Boolean, reflect: true })
    public selected: boolean = false;

    @property({ type: String })
    public value: string = "";

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menuitem");
    }

    override render() {
        return html`<slot></slot>`;
    }
}
