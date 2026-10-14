/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { SemanticColorName } from "@glimmer/design-tokens";
import { GlimmerElement } from "@glimmer/elements/base";
import { SlotPresenceController, attribute, booleanAttribute, element, html, nothing } from "@glimmer/lit";
import "../button";
import styles from "./message.styles";

@element
export class GlMessage extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    variant: SemanticColorName | "" | null = null;

    @booleanAttribute()
    quiet: boolean = false;

    @attribute()
    icon: string | null = null;

    @booleanAttribute()
    loading: boolean = false;

    private _slots = new SlotPresenceController(this, "actions");

    private _defaultIconForVariant(variant: SemanticColorName | "" | null) {
        switch (variant) {
            case "success":
                return "check_circle";
            case "accent":
                return "lightbulb_circle";
            case "danger":
                return "error";
            default:
                return "info";
        }
    }

    override render() {
        const icon = this.icon ?? this._defaultIconForVariant(this.variant);

        const actions = this._slots.has("actions")
            ? html`<gl-button-group part="actions" align="right">
                  <slot name="actions"></slot>
              </gl-button-group>`
            : nothing;

        return html`<div part="body">
                <div part="icon"><gl-icon ?spin=${this.loading}>${this.loading ? "" : icon}</gl-icon></div>
                <div part="description"><slot></slot></div>
            </div>
            ${actions}`;
    }
}
