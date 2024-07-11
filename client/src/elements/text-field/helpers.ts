/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { SlotPresenceController, html, nothing } from "@glimmer/lit";

export interface IFieldWithLabel {
    label?: string | undefined;
    required?: boolean;
    requiredIndicator?: string | undefined;
    ariaLabel: string | null;
}

export function renderFieldLabel(field: IFieldWithLabel, slots: SlotPresenceController) {
    const { label, required, requiredIndicator } = field;

    if (!label) {
        return nothing;
    }

    field.ariaLabel = label;

    const indicator = requiredIndicator ?? "*";
    const hasSuffix = slots.has("label-suffix");
    const suffix = hasSuffix ? html`<div part="label-suffix"><slot name="label-suffix"></slot></div>` : nothing;

    return html`<div part="label">
        <label for="input">${label}${required ? indicator : nothing}</label>
        ${suffix}
    </div>`;
}

export interface IFieldWithError extends HTMLElement {
    hasUserInteracted: boolean;
    checkValidity(): boolean;
    validationMessage: string | null;
}

export function renderFieldError(field: IFieldWithError | null, hideInGroup: boolean = true) {
    if (!field) {
        return null;
    }

    const { hasUserInteracted, validationMessage } = field;

    const hasError = hasUserInteracted && !field.checkValidity();
    const inGroup = hideInGroup && field.closest("[role=group]");

    if (!hasError || inGroup) {
        return nothing;
    }

    return html`<div part="error">${validationMessage}</div>`;
}
