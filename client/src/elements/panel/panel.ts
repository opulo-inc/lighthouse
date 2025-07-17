/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";
import { GlimmerElement } from "@glimmer/elements/base";
import { SlotPresenceController, attribute, element, html, nothing } from "@glimmer/lit";
import styles from "./panel.styles";

@element
export class GlPanel extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    variant: SemanticColorName | "" | null = null;

    @attribute({ reflect: false })
    override title: string = "";

    @attribute({ reflect: false })
    icon: string | undefined;

    private _slots = new SlotPresenceController(this, "title", "actions", "footer");

    override render() {
        const variant = this.variant;
        const hasTitle = this.title || this._slots.has("title");
        const hasIconSlot = this._slots.has("icon");
        const hasIconAttribute = !!this.icon;
        const hasIcon = hasIconAttribute || hasIconSlot;
        const hasActions = this._slots.has("actions");
        const hasHeader = hasTitle || hasIcon || hasActions;
        const hasFooter = this._slots.has("footer");

        const variantIcon = this._iconForVariant(variant);

        const iconFromSlot = hasIconSlot ? html`<slot name="icon" part="icon"></slot>` : null;
        const iconFromProperty = hasIconAttribute ? html`<gl-icon part="icon">${this.icon}</gl-icon>` : null;
        const iconFromVariant = variantIcon ? html`<gl-icon part="icon">${variantIcon}</gl-icon>` : null;
        const icon = iconFromSlot ?? iconFromProperty ?? iconFromVariant ?? nothing;

        const header = hasHeader
            ? html`<div part="header">
                  ${icon}
                  <div part="title"><slot name="title">${this.title}</slot></div>
                  <div class="spacer"></div>
                  <div part="actions"><slot name="actions"></slot></div>
              </div>`
            : nothing;
        const footer = hasFooter ? html` <div part="footer"><slot name="footer"></slot></div>` : nothing;

        return html`
            <div part="base">
                ${header}
                <div part="body"><slot></slot></div>
                ${footer}
            </div>
        `;
    }

    private _iconForVariant(variant: SemanticColorName | "" | null) {
        switch (variant) {
            case "success":
                return "check_circle";
            case "accent":
                return "lightbulb_circle";
            case "danger":
                return "error";
            case "":
            case null:
                return null;
            default:
                return "info";
        }
    }
}
