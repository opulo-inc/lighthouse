/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { element, html, queryAssignedElements } from "@glimmer/lit";
import { renderFieldError, type IFieldWithError } from "../text-field/helpers";
import styles from "./field-group.styles";

type ElementWithValidity = HTMLElement & IFieldWithError;

@element
export class GlFieldGroup extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    override role: string | null = "group";

    override render() {
        const error = renderFieldError(this._errorField, false);
        return html`<div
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
