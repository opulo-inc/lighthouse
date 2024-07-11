/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, element, html, queryAssignedElements, SlotPresenceController } from "@glimmer/lit";
import { renderFieldError, renderFieldLabel, type IFieldWithError } from "../text-field/helpers";
import styles from "./field-group.styles";

type ElementWithValidity = HTMLElement & IFieldWithError;

@element
export class GlFieldGroup extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override role: string | null = "group";

    @attribute()
    label?: string | undefined;

    private _slots = new SlotPresenceController(this, "label-suffix");

    override render() {
        const label = renderFieldLabel(this, this._slots);
        const error = renderFieldError(this._errorField, false);
        return html`${label}
            <div
                part="fields"
                @input=${this._handleChange}
                @change=${this._handleChange}
                @--invalid=${this._handleChange}>
                <slot></slot>
            </div>
            ${error}`;
    }

    @queryAssignedElements()
    private _slotted!: HTMLElement[];

    private get _fields(): ElementWithValidity[] {
        return this._slotted.filter((e) => "validationMessage" in e) as ElementWithValidity[];
    }

    private get _errorField() {
        for (const f of this._fields) {
            if (f.validationMessage) {
                return f;
            }
        }
        return null;
    }

    private _handleChange = (e: Event) => {
        this.requestUpdate();
    };
}
