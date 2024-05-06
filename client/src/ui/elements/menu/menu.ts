/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsAnchorLike, css, customElement, html, property, type PropertyValueMap } from "@glimmer/base/lit";
import { HasSingleOrMultiSelection } from "@glimmer/base/lit/selectable";
import { GlimmerElement } from "@glimmer/ui/internals";
import { spacingStyles, type Spacing } from "@glimmer/ui/internals/spacing";
import menuStyles from "./menu.styles";

@customElement("gl-menu")
export class GlMenu extends HasSingleOrMultiSelection(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, spacingStyles, menuStyles];

    @property({ type: Boolean })
    striped: boolean = false;

    @property({ type: Boolean })
    hoverable: boolean = false;

    @property({ type: String })
    spacing: Spacing = "";

    protected override firstUpdated(_changedProperties: PropertyValueMap<any>): void {
        // Apply the selected attribute after the first render since the items
        // won't be part of the DOM until after the render.
        // const selectedAttr = this.getAttribute("selected") ?? "";
        // if (selectedAttr) {
        //     this.selected = selectedAttr;
        // }
    }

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
                padding-inline: var(--spacing);
                padding-block: var(--spacing);
                user-select: none;
            }

            :host(:not([disabled]):hover) {
                cursor: pointer;
                color: red;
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
