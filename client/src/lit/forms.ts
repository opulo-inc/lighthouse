/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { unflatten, type UnflattenResult } from "@glimmer/common/object";
import { isArray } from "@glimmer/common/types";

/** Helpers for working with HTML forms. */

interface UnknownFormControl extends Element {
    name?: string;
    disabled?: boolean;
    type?: string;
    value?: string;
    valueAsNumber?: number;
    checked?: boolean;
    multiple?: boolean;
    files?: File[];
}

/** Options for `getFormData()` and `getControlValue()` */
export type GetFormDataOptions = {
    /** Number fields will be read via `.valueAsNumber` (a `number`) instead of `.value` (a `string`) */
    convertNumbers?: boolean;
    /** Checkboxes will be read as `true` or `false` instead of `"on"` or `undefined`. */
    convertCheckboxes?: boolean;
    /** Multiple fields with the same name will result in an array of values. */
    mergeRepeated?: boolean;
    /** Fields marked `disabled` will be included. */
    includeDisabled?: boolean;
    /** The result will be passed through `unflatten()` to re-structure the data. */
    unflatten?: boolean;
};

export type ExtFormDataValue = string | number | File | boolean | (string | number | File | boolean)[];
export type ExtFormData = Record<string, ExtFormDataValue>;

/** Helper function for plucking form controls with correct typing */
function getFormControls(
    form_or_elements: HTMLFormElement | HTMLFormControlsCollection | HTMLElement[],
): (HTMLElement & UnknownFormControl)[] {
    if (form_or_elements instanceof HTMLFormElement) {
        return [...form_or_elements.elements] as HTMLElement[];
    }
    if (form_or_elements instanceof HTMLFormControlsCollection) {
        return [...form_or_elements] as HTMLElement[];
    }
    return form_or_elements;
}

/**
 * Gets the data from the given <form> and turns it into a Record.
 *
 * This is a modification of the algorithm used by `FormData()`'s constructor, see `GetFormDataOptions` for details.
 *
 * References:
 * - https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-form-data-set
 */
export function getFormData(
    form_or_elements: HTMLFormElement,
    options?: GetFormDataOptions,
): ExtFormData | UnflattenResult<ExtFormDataValue> {
    options = {
        convertNumbers: true,
        convertCheckboxes: true,
        mergeRepeated: true,
        includeDisabled: false,
        unflatten: true,
        ...options,
    };

    const result: ExtFormData = {};
    const controls = getFormControls(form_or_elements);

    // TODO: Validate form?

    for (const control of controls) {
        const name = control.name;
        const data = getControlValue(control, options);
        if (!name || data == null) {
            continue;
        }
        let current = result[name];

        if (!options.mergeRepeated || current == null) {
            result[name] = data;
            continue;
        }

        if (!isArray(current)) {
            current = [current];
        }

        result[name] = isArray(data) ? [...current, ...data] : [...current, data];
    }

    if (options.unflatten) {
        return unflatten(result);
    }
    return result;
}

/**
 * Gets the value of a control based on the control's type, so, for example, number fields will return a number.
 */
export function getControlValue(control: HTMLElement, options: GetFormDataOptions): ExtFormDataValue | undefined {
    if (!predicates.isParticipating(control)) {
        return;
    }
    if (!options.includeDisabled && predicates.isDisabled(control)) {
        return;
    }

    // Buttons are ignored
    if (predicates.isButton(control)) {
        return;
    }

    // Numeric inputs
    if (predicates.isNumber(control)) {
        return options.convertNumbers ? (control.valueAsNumber ?? control.value) : control.value;
    }

    // Radio inputs
    if (predicates.isRadio(control)) {
        return control.checked ? control.value : undefined;
    }

    // Checkboxes
    if (predicates.isCheckbox(control)) {
        if (options.convertCheckboxes) {
            return control.checked;
        } else {
            return control.checked ? (control.value ?? "on") : undefined;
        }
    }

    // Multi-select
    if (predicates.isMultipleSelect(control)) {
        return [...control.querySelectorAll<HTMLElement & { value: string }>(`[selected], [aria-selected="true"]`)].map(
            (e) => e.value,
        );
    }

    // Files
    if (predicates.isFile(control)) {
        if (control.multiple) {
            return control.files;
        } else {
            return control.files.at(0);
        }
    }

    // All else failed, just return .value
    return control.value;
}

/** Predicates to help determine what sort of form control we're working with */
export const predicates = {
    isParticipating(control: Element): control is HTMLElement & UnknownFormControl & { name: string } {
        return "name" in control && !!control.name && !control.closest("datalist");
    },
    isConstraintValidation(control: Element): control is HTMLElement & ConstraintValidation {
        return "checkValidity" in control;
    },
    isDisabled(control: Element & { disabled?: boolean }) {
        return control.disabled || control.matches(":disabled, [aria-disabled]");
    },
    isRequired(control: Element & { required?: boolean }) {
        return control.required || control.ariaRequired == "true";
    },
    isButton(control: Element): boolean {
        return control.matches(
            `button, input[type="button"], input[type="reset"], input[type="submit"], input[type="image"], [role="button"]`,
        );
    },
    isNumber(control: Element): boolean {
        return control.matches(`input[type="number"], input[type="range"], [role="slider"], [role="spinbutton"]`);
    },
    isRadio(control: Element): boolean {
        return control.matches(`input[type="radio"], [role="radio"]`);
    },
    isCheckbox(control: Element): boolean {
        return control.matches(`input[type="checkbox"], [role="checkbox"], [role="switch"]`);
    },
    isSelect(control: Element): boolean {
        return control.matches(`select, [role="combobox"], [role="listbox"], [role="menu"]`);
    },
    isSingleSelect(control: Element): boolean {
        return control.matches(`select:not([multiple]), [role="combobox"]:not([multiple])`);
    },
    isMultipleSelect(control: Element): boolean {
        return control.matches(`select[multiple], [role="listbox"], [role="menu"], [role="combobox"][multiple]`);
    },
    isFile(control: Element & { files?: File[] }): control is Element & { files: File[]; multiple?: boolean } {
        return control.files != null;
    },
};

/** Elements that support constraint validation implement this interface.
 *
 * Refs:
 * - https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#the-constraint-validation-api
 */
export interface ConstraintValidation {
    readonly willValidate: boolean;
    readonly validity: ValidityState;
    readonly validationMessage: string;
    checkValidity(): boolean;
    reportValidity(): boolean;
    required?: boolean;
}

/**
 * Returns a map of constraint validation errors from a list of elements or
 * from a form.
 *
 * The map key is the element's `name` attribute the map value is the validation
 * message itself. Elements without a `name` attribute are excluded.
 */
export function collectValidationMessages(form_or_elements: HTMLFormElement | HTMLElement[]): Map<string, string> {
    const controls = getFormControls(form_or_elements);

    const result = new Map<string, string>();

    for (const control of controls) {
        if (!predicates.isParticipating(control)) {
            continue;
        }
        if (!predicates.isConstraintValidation(control)) {
            continue;
        }
        if (!control.validationMessage) {
            continue;
        }
        result.set(control.name, control.validationMessage);
    }

    return result;
}

/**
 * Like `collectionValidationMessages()`, but returns a set of unique messages.
 */
export function collectUniqueValidationMessages(form_or_elements: HTMLFormElement | HTMLElement[]): Set<string> {
    const results = collectValidationMessages(form_or_elements);
    return new Set(results.values());
}
