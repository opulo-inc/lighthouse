/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { unflatten, type UnflattenResult } from "@glimmer/common/object";
import { isArray } from "@glimmer/common/types";

/** Helpers for working with HTML forms. */

/**
 * Gets the data from the given <form> and turns it into a Record.
 *
 * This is a modification of the algorithm used by `FormData()`'s constructor.
 *
 * Depending on the provided options, additional transformations are done:
 *
 * - `convertNumbers`: number fields are read via `.valueAsNumber`.
 * - `convertCheckboxes`: checkboxes are converted to `true` or `false`.
 * - `includeDisabled`: fields marked `disabled` are also included.
 * - `mergeRepeated`: multiple fields with the same name will result in an array of values.
 * - `unflatten`: the result is passed through `unflatten()` to re-structure the data.
 *
 * References:
 * - https://html.spec.whatwg.org/multipage/form-control-infrastructure.html#constructing-form-data-set
 */
export function getFormData(
    form: HTMLFormElement,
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
    const controls: UnknownFormControl[] = [...form.elements];

    // TODO: Validate form?

    for (const control of controls) {
        const name = control.name;
        const data = getControlData(control, options);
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

function getControlData(control: UnknownFormControl, options: GetFormDataOptions) {
    if (!control.name) {
        return null;
    }
    if (!options.includeDisabled && (control.disabled || control.matches(":disabled, [aria-disabled]"))) {
        return null;
    }
    if (control.closest("datalist")) {
        return null;
    }

    // Buttons are ignored
    if (
        control.matches(
            `button, input[type="button"], input[type="reset"], input[type="submit"], input[type="image"], [role="button"]`,
        )
    ) {
        return;
    }

    // Numeric inputs
    if (control.matches(`input[type="number"], input[type="range"], [role="slider"], [role="spinbutton"]`)) {
        return options.convertNumbers ? (control.valueAsNumber ?? control.value) : control.value;
    }

    // Radio inputs
    if (control.matches(`input[type="radio"], [role="radio"]`)) {
        return control.checked ? control.value : null;
    }

    // Checkboxes
    if (control.matches(`input[type="checkbox"], [role="checkbox"], [role="switch"]`)) {
        if (options.convertCheckboxes) {
            return control.checked;
        } else {
            return control.checked ? (control.value ?? "on") : null;
        }
    }

    // Multi-select
    if (control.matches(`select[multiple], [role="listbox"], [role="menu"], [role="combobox"]`)) {
        return [...control.querySelectorAll<HTMLElement & { value: string }>(`[selected], [aria-selected="true"]`)].map(
            (e) => e.value,
        );
    }

    // Files
    if (control.files != null) {
        if (control.multiple) {
            return control.files;
        } else {
            return control.files.at(0);
        }
    }

    // All else failed, just return .value
    return control.value;
}

export type ExtFormDataValue = string | number | File | boolean | (string | number | File | boolean)[];
export type ExtFormData = Record<string, ExtFormDataValue>;

export interface UnknownFormControl extends Element {
    name?: string;
    disabled?: boolean;
    type?: string;
    value?: string;
    valueAsNumber?: number;
    checked?: boolean;
    multiple?: boolean;
    files?: File[];
}

export type GetFormDataOptions = {
    convertNumbers?: boolean;
    convertCheckboxes?: boolean;
    mergeRepeated?: boolean;
    includeDisabled?: boolean;
    unflatten?: boolean;
};
