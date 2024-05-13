/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { property, type PropertyDeclaration, type PropertyValueMap } from "./aliases";
import { HasElementInternals, internals } from "./element-internals";
import type { MixinBase, MixinReturn } from "./mixin";

/**
 * Mixin for CustomElements that are form associated.
 *
 * References:
 * - https://css-tricks.com/creating-custom-form-controls-with-elementinternals/
 * - https://webkit.org/blog/13711/elementinternals-and-form-associated-custom-elements/
 * - https://github.com/material-components/material-web/blob/b73792a37e84a5fa78d9e91dee4a1931a0e0b36d/labs/behaviors/form-associated.ts
 * - https://html.spec.whatwg.org/multipage/custom-elements.html#custom-element-reactions
 */

export type FormValue = FormDataEntryValue | FormData;
export type FormRestoreState = FormDataEntryValue | Array<[string, FormDataEntryValue]>;
export type FormRestoreReason = "restore" | "autocomplete";

export const getFormValue = Symbol("getFormValue");
export const getFormState = Symbol("getFormState");
export const updateFormValue = Symbol("updateFormValue");
export const getFormValidity = Symbol("getFormValidity");
export const updateFormValidity = Symbol("updateFormValidity");

/**
 * Mixin for elements that participate in forms.
 */
export const IsFormAssociated = <T extends MixinBase>(superClass: T) => {
    class IsFormAssociated extends HasElementInternals(superClass) {
        static readonly formAssociated = true;

        /* Properties below conform to the common interface for form elements */

        get form() {
            return this[internals].form;
        }

        get labels() {
            return this[internals].labels;
        }

        /* From Material Components: manually deal with name and disabled
           since normal form control elements expect these to be updated
           synchronously, and Lit updates attributes asynchronously. */

        @property({ noAccessor: true })
        get name() {
            return this.getAttribute("name") ?? "";
        }
        set name(name: string) {
            this.setAttribute("name", name);
            /* requestUpdate() is called in attributedChangedCallback() */
        }

        @property({ type: Boolean, noAccessor: true })
        get disabled() {
            return this.hasAttribute("disabled");
        }
        set disabled(disabled: boolean) {
            this.toggleAttribute("disabled", disabled);
            /* requestUpdate() is called in attributedChangedCallback() */
        }

        get validity() {
            return this[internals].validity;
        }
        get validationMessage() {
            return this[internals].validationMessage;
        }
        get willValidate() {
            return this[internals].willValidate;
        }

        checkValidity() {
            return this[internals].checkValidity();
        }
        reportValidity() {
            return this[internals].reportValidity();
        }

        /* Properties below are element-private APIs. */

        /**
         * Returns the current form value
         *
         * Form *values* are used when constructing FormData, so they must adhere
         * to those limitations: it must be a string, a file, a FormData
         * instance, or null.
         */
        [getFormValue](): FormValue | null {
            return null;
        }

        /**
         * Returns the current form state
         *
         * By default, form state is the same as form value, however, this can
         * be used to pass a different state to ElementInternals.setFormValue
         * for later restoration.
         */
        [getFormState](): FormValue | null {
            return this[getFormValue]();
        }

        /**
         * Updates this element's form value and state.
         */
        [updateFormValue](): void {
            this[internals].setFormValue(this[getFormValue](), this[getFormState]());
        }

        /**
         * Determine the current validity state.
         *
         * By default, returns an empty object, signalling that the input
         * is valid.
         */
        [getFormValidity](): { validity?: ValidityStateFlags; message?: string; anchor?: HTMLElement } {
            return {};
        }

        /**
         * Updates this element's validity state.
         */
        [updateFormValidity](): void {
            const { validity, message, anchor } = this[getFormValidity]() ?? {};
            this[internals].setValidity(validity ?? {}, message ?? undefined, anchor ?? undefined);
        }

        override attributeChangedCallback(name: string, old: string | null, value: string | null) {
            /* Manually invoke requestUpdate() for `name` and `disabled` to avoid
               callback loop nonsense. */
            if (name === "name" || name === "disabled") {
                /* Disabled is only false if the attribute is missing and null. */
                const oldValue = name === "disabled" ? old !== null : old;
                // Trigger a lit update when the attribute changes.
                this.requestUpdate(name, oldValue);
                return;
            }

            super.attributeChangedCallback(name, old, value);
        }

        override requestUpdate(name?: PropertyKey, oldValue?: unknown, options?: PropertyDeclaration) {
            super.requestUpdate(name, oldValue, options);
            /* Update the form value whenever properties change.
               This is done synchronously at this stage in the lifecycle to
               make sure that the data is updated before other event listeners
               are called. */
            this[updateFormValue]();
            this[updateFormValidity]();
        }

        protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
            super.firstUpdated(_changedProperties);
            /* Update the form value here to gather any initial values that might have been populated with the first
               call to render() */
            this[updateFormValue]();
            this[updateFormValidity]();
        }

        /* Below are standard form-associated lifecycle callbacks */

        /**
         * Called when the associated form element changes to form.
         */
        formAssociatedCallback?(form: HTMLFormElement): void;

        /**
         * Called when the disabled state of the element changes.
         */
        formDisabledCallback(disabled: boolean) {
            this.disabled = disabled;
        }

        /**
         * Called when the form is being reset.
         * For example, when the user presses an input[type=reset] button.
         * Custom element should clear whatever value set by the user.
         */
        formResetCallback?(): void;

        /**
         * Called when the browser is trying to restore element's state.
         *
         * If reason is "autocomplete", the browser is trying to autofill on
         * behalf of user.
         */
        formStateRestoreCallback?(state: FormRestoreState | null, reason: FormRestoreReason): void;
    }

    return IsFormAssociated as MixinReturn<T, IsFormAssociated>;
};
