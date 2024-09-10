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
export const onReportValidity = Symbol("onReportValidity");

const privateHandleInvalid = Symbol("privateHandleInvalid");

/** Like the built-in invalid event, but bubbles */
export class InvalidEvent extends Event {
    constructor() {
        super("--invalid", { bubbles: true, composed: true });
    }
}

/**
 * Mixin for elements that participate in forms.
 *
 * Classes should at minimum implement [getFormValue]. This method will automatically be called whenever the Element
 * is updated and will update the form value for the Element.
 *
 * Classes can optionally implement [getFormValidity] to participate in constraint validation.
 */
export const IsFormAssociated = <T extends MixinBase>(superClass: T) => {
    class IsFormAssociated extends HasElementInternals(superClass) {
        static readonly formAssociated = true;

        /* Properties below conform to the common interface for form control elements */

        /**
         * Returns a reference to the parent <form> element.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#form
         */
        get form(): HTMLFormElement | null {
            return this[internals].form;
        }

        /**
         * Returns a list of <label> elements that are labels for this element.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/labels
         */
        get labels(): NodeList {
            return this[internals].labels;
        }

        /* Note: From Material Components: manually deal with name and disabled
           since normal form control elements expect these to be updated
           synchronously, and Lit updates attributes asynchronously. */

        /**
         * A string that represents the element's name attribute, containing a name that identifies the element when
         * submitting the form.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#name
         */
        @property({ noAccessor: true })
        get name() {
            return this.getAttribute("name") ?? "";
        }
        set name(name: string) {
            this.setAttribute("name", name);
            /* requestUpdate() is called in attributedChangedCallback() */
        }

        /**
         * A boolean that represents the element's disabled attribute, indicating that the control is not available for
         * interaction. The input values will not be submitted with the form.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement/disabled
         */
        @property({ type: Boolean, noAccessor: true })
        get disabled() {
            return this.hasAttribute("disabled");
        }
        set disabled(disabled: boolean) {
            this.toggleAttribute("disabled", disabled);
            /* requestUpdate() is called in attributedChangedCallback() */
        }

        /**
         * Returns the element's current validity state.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#validity
         */
        get validity(): ValidityState {
            this[updateFormValidity]();
            return this[internals].validity;
        }

        /**
         * Returns a localized message that describes the validation constraints that the control does not satisfy
         * (if any). This is the empty string if the control is not a candidate for constraint validation (willValidate
         * is false), or it satisfies its constraints.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#validationMessage
         */
        get validationMessage(): string {
            this[updateFormValidity]();
            return this[internals].validationMessage;
        }

        /**
         * Returns whether the element is a candidate for constraint validation.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#willValidate
         */
        get willValidate(): boolean {
            this[updateFormValidity]();
            return this[internals].willValidate;
        }

        /**
         * Returns a boolean value that is false if the element is a candidate for constraint validation, and it does
         * not satisfy its constraints. In this case, it also fires an invalid event at the element. It returns true if
         * the element is not a candidate for constraint validation, or if it satisfies its constraints.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#checkvalidity
         */
        checkValidity(): boolean {
            this[updateFormValidity]();
            return this[internals].checkValidity();
        }

        /**
         * Runs the checkValidity() method, and if it returns false (for an invalid input or no pattern attribute
         * provided), then it reports to the user that the input is invalid in the same manner as if you submitted a
         * form.
         *
         * MDN: https://developer.mozilla.org/en-US/docs/Web/API/HTMLInputElement#reportvalidity
         */
        reportValidity(): boolean {
            this[updateFormValidity]();
            return this[internals].reportValidity();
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
        formResetCallback?(): void | Promise<void>;

        /**
         * Called when the browser is trying to restore element's state.
         *
         * If reason is "autocomplete", the browser is trying to autofill on
         * behalf of user.
         */
        formStateRestoreCallback?(state: FormRestoreState | null, reason: FormRestoreReason): void;

        /* Properties below are APIs mean to be used by the Element itself */

        /**
         * Returns the current form value
         *
         * Form *values* are used when constructing FormData, so they must adhere to those limitations: it must be a
         * string, a file, a FormData instance, or null.
         *
         * Subclasses *must* implement this method.
         */
        [getFormValue](): FormValue | null {
            throw new Error("implement [getFormValue]");
        }

        /**
         * Returns the current form state
         *
         * By default, form state is the same as form value, however, this can be used to pass a different state to
         * ElementInternals.setFormValue for later restoration.
         */
        [getFormState](): FormValue | null {
            return this[getFormValue]();
        }

        /**
         * Updates this element's form value and state.
         *
         * Subclasses generally shouldn't need to override this.
         */
        [updateFormValue](): void {
            this[internals].setFormValue(this[getFormValue](), this[getFormState]());
        }

        /**
         * Determine the current validity state, called as part of the validity lifecycle.
         *
         * By default, returns an empty object, signalling that the input is valid. Subclasses *should* implement this
         * if the element participates in constraint validation.
         */
        [getFormValidity](): { validity?: ValidityStateFlags; message?: string; anchor?: HTMLElement } {
            return {};
        }

        /**
         * Updates this element's validity state, called as part of the validity lifecycle.
         *
         * Subclasses generally shouldn't need to override this.
         */
        [updateFormValidity](): void {
            if (!this.hasUpdated) {
                return;
            }
            const { validity, message, anchor } = this[getFormValidity]() ?? {};
            this[internals].setValidity(validity ?? {}, message ?? undefined, anchor ?? undefined);
        }

        /**
         * A callback that's invoked when the element needs to report its validity state to the user.
         *
         * Subclasses can implement this to customize how errors are shown to the user or update their
         * state based on validity.
         */
        [onReportValidity]?(invalidEvent: Event | null) {}

        /* Below are Lit lifecycle callbacks needed to implement this behavior. */

        override connectedCallback(): void {
            super.connectedCallback();

            this.addEventListener("invalid", this[privateHandleInvalid]);
        }

        override disconnectedCallback(): void {
            super.disconnectedCallback();

            this.removeEventListener("invalid", this[privateHandleInvalid]);
        }

        [privateHandleInvalid] = (e: Event) => {
            if (this[onReportValidity]) {
                this[onReportValidity](e);
            }
            this.dispatchEvent(new InvalidEvent());
        };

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
    }

    return IsFormAssociated as MixinReturn<T, IsFormAssociated>;
};
