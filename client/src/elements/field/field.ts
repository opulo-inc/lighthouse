/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Generic container for form fields.
 *
 * Refs:
 * - https://primer.style/ui-patterns/forms/overview
 * - https://opensource.adobe.com/spectrum-web-components/components/field-label/
 * - https://bulma.io/documentation/form/general/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    attribute,
    booleanAttribute,
    element,
    html,
    nothing,
    queryAssignedElements,
    SlotPresenceController,
} from "@glimmer/lit";
import { collectUniqueValidationMessages, predicates } from "@glimmer/lit/forms";
import styles from "./field.styles";

@element
export class GlField extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    public label: string | undefined = undefined;

    @booleanAttribute()
    public required: boolean | undefined = undefined;

    @attribute()
    public caption: string | undefined = undefined;

    @attribute()
    public validationMessage: string | undefined = undefined;

    @attribute()
    public controlLayout: "separate" | "combined" | "switch" | "buttons" | undefined = undefined;

    @booleanAttribute()
    public horizontal: boolean = false;

    @queryAssignedElements({ slot: "" })
    private __controls!: HTMLElement[];

    private get _controls() {
        return this.__controls.filter(predicates.isParticipating);
    }

    private _slots = new SlotPresenceController(this, "label-addons");

    override connectedCallback(): void {
        super.connectedCallback();
        // Invalid doesn't bubble, so listen for the event during the capture phase.
        this.listen(
            "invalid",
            (e) => {
                this._updateValidity();
            },
            { capture: true },
        );
    }

    override render() {
        const hasLabelAddons = this._slots.has("label-addons");
        const validationMessage = this.validationMessage
            ? html`<div part="validation">${this.validationMessage}</div>`
            : nothing;
        const caption = this.caption ? html`<div part="caption">${this.caption}</div>` : nothing;

        const label = this.label
            ? html`<label part="label">
                  <div part="label-text">
                      ${this.label} ${this.required ? html`<span part="required-indicator">*</span>` : nothing}
                  </div>
                  ${hasLabelAddons
                      ? html`<div part="label-addons">
                            <slot name="label-addons"></slot>
                        </div>`
                      : nothing}
              </label>`
            : nothing;

        const control = html` <div part="control" @change=${this._handleControlChange}>
            <slot @slotchange=${this._handleControlSlotChange}></slot>
        </div>`;

        return html` ${label} ${control} ${validationMessage} ${caption} `;
    }

    private _updateValidity() {
        const controls = this._controls;
        this.validationMessage = [...collectUniqueValidationMessages(controls)].join(", ");
    }

    private _updateRequired() {
        this.required = this._controls.some(predicates.isRequired);
    }

    private _updateLayoutForSwitches() {
        // If there's only one control and it's a switch, change our layout to better suit showing those elements.
        if (this.controlLayout) {
            return;
        }
        const controls = this._controls;
        if (controls.length !== 1 || !controls[0] || !predicates.isCheckbox(controls[0])) {
            return;
        }
        this.controlLayout = "switch";
    }

    private _handleControlChange() {
        this._updateValidity();
    }

    private _handleControlSlotChange() {
        this._updateRequired();
        this._updateLayoutForSwitches();
    }
}
