/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Form control for text-based input.
 *
 * Based on work from vscode-elements, spectrum, material web components, and
 * shoelace.
 *
 * See:
 * - https://github.com/vscode-elements/elements/blob/822f1c29cb746e3169d75dd83476527ad6eb2fbc/src/vscode-textfield/vscode-textfield.ts
 * - https://github.com/material-components/material-web/blob/b73792a37e84a5fa78d9e91dee4a1931a0e0b36d/textfield/internal/text-field.ts
 * - https://github.com/adobe/spectrum-web-components/blob/5a190518814f85cfd2e345ad6a0add1378c05bf4/packages/textfield/src/Textfield.ts
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsFormAssociated,
    SlotPresenceController,
    attribute,
    booleanAttribute,
    classMap,
    defaultSlot,
    element,
    getFormValidity,
    getFormValue,
    html,
    ifDefined,
    live,
    numberAttribute,
    onReportValidity,
    query,
    queryAssignedElements,
    state,
    updateFormValidity,
    updateFormValue,
    type FormRestoreReason,
} from "@glimmer/lit";
import { GlButton } from "../button";
import "../icon";
import { renderFieldError, renderFieldLabel } from "./helpers";
import styles from "./text-field.styles";

type InputTypes =
    | "text"
    | "number"
    | "date"
    | "datetime-local"
    | "email"
    | "month"
    | "password"
    | "search"
    | "tel"
    | "time"
    | "week";

@element
export class GlTextField extends IsFormAssociated(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    override role = "input";

    /* Properties and methods compatible with <input> elements */

    @attribute()
    autocomplete: "on" | "off" | undefined = undefined;

    @attribute()
    override autofocus: boolean = false;

    @attribute()
    defaultValue: string = "";

    // disabled inherited from IsFormAssociated

    @booleanAttribute()
    invalid: boolean = false;

    @numberAttribute()
    max: number | undefined = undefined;

    @numberAttribute({ attribute: "maxlength" })
    maxLength: number | undefined = undefined;

    @numberAttribute()
    min: number | undefined = undefined;

    @numberAttribute({ attribute: "minlength" })
    minLength: number | undefined = undefined;

    // name inherited from IsFormAssociated

    @attribute()
    pattern: string | undefined = undefined;

    @attribute()
    placeholder: string | undefined = undefined;

    @booleanAttribute()
    readonly: boolean = false;

    @booleanAttribute()
    required: boolean = false;

    @numberAttribute()
    step: number | undefined = undefined;

    @attribute()
    type: InputTypes = "text";

    @state()
    private _value = "";

    @attribute({ reflect: false })
    set value(value: string) {
        this._value = value;
        this[updateFormValue]();
    }
    get value(): string {
        return this._value;
    }

    get valueAsNumber(): number {
        return this._input.valueAsNumber;
    }
    set valueAsNumber(value: number) {
        this._input.valueAsNumber = value;
        this.value = this._input.value;
    }

    public override focus() {
        this._input.focus();
    }

    /* Additional properties not found on <input> */

    /**
     * Sets the label text for the input.
     *
     * Unlike <input>, <gl-text-field> contains and manages the <label> element
     * internally, so you just need to specify the text for the label here.
     */
    @attribute()
    label?: string | undefined;

    @attribute()
    requiredIndicator?: string;

    @booleanAttribute()
    horizontal: boolean = false;

    get toggles(): Map<string, boolean> {
        const result = new Map();
        for (const toggle of this._toggles) {
            result.set(toggle.name, toggle.checked);
        }
        return result;
    }

    set toggles(value: Map<string, boolean>) {
        for (const toggle of this._toggles) {
            toggle.checked = value.get(toggle.name) ?? toggle.checked;
        }
    }

    @attribute()
    suffix: string | null = null;

    /* Variants */

    @booleanAttribute()
    quiet: boolean = false;

    /* Form-related internals */

    override [getFormValue]() {
        return this.value;
    }

    override [getFormValidity]() {
        if (!this._input) {
            return {};
        }
        return {
            validity: this._input?.validity,
            message: this._input?.validationMessage,
            anchor: this._input,
        };
    }

    override [onReportValidity](e: Event | null) {
        // Turn off user-agent popup
        e?.preventDefault();
        this.hasUserInteracted = true;
    }

    override async formResetCallback() {
        this.hasUserInteracted = false;
        this.value = this.defaultValue;
        this.requestUpdate();
        await this.updateComplete;
        this[updateFormValidity]();
    }

    override formStateRestoreCallback(state: string | null, reason: FormRestoreReason): void {
        if (state) {
            this.value = state;
        }
    }

    /* Private state and properties */

    @state()
    public hasUserInteracted = false;

    private _slots = new SlotPresenceController(this, defaultSlot, "prefix", "suffix", "label-suffix");

    @query("input", true)
    private _input!: HTMLInputElement;

    @queryAssignedElements({ selector: "gl-button[toggle]" })
    private _toggles!: GlButton[];

    /* Render & inner events */

    override connectedCallback(): void {
        super.connectedCallback();

        // This ensures that code that checks our aria role sees this the same an <input type="number">, which has an
        // implicit aria rule of "spinbutton".
        if (this.type == "number") {
            this.role = "spinbutton";
        }
    }

    override render() {
        const hasSlotted = this._slots.has();
        const hasPrefix = this._slots.has("prefix");
        const hasSuffix = this.suffix || this._slots.has("suffix");
        const hasError = this.hasUserInteracted && !this.checkValidity();

        const label = renderFieldLabel(this, this._slots);
        const error = renderFieldError(this);

        return html`${label}
            <div part="control" class=${classMap({ error: hasError })} @click=${this._handleControlClick}>
                <div part="prefix" aria-hidden=${hasPrefix ? "false" : "true"}>
                    <slot name="prefix"></slot>
                </div>
                <div part="input-container">
                    <input
                        id="input"
                        type=${this.type}
                        ?autofocus=${this.autofocus}
                        autocomplete=${ifDefined(this.autocomplete)}
                        aria-label=${ifDefined(this.label)}
                        ?disabled=${this.disabled}
                        max=${ifDefined(this.max)}
                        maxlength=${ifDefined(this.maxLength)}
                        min=${ifDefined(this.min)}
                        minlength=${ifDefined(this.minLength)}
                        name=${ifDefined(this.name)}
                        pattern=${ifDefined(this.pattern)}
                        placeholder=${ifDefined(this.placeholder)}
                        ?readonly=${this.readonly}
                        ?required=${this.required}
                        step=${ifDefined(this.step)}
                        .value="${live(this.value)}"
                        @blur=${this._handleBlur}
                        @change=${this._handleChange}
                        @input=${this._handleInput}
                        @keydown=${this._handleKeyDown} />
                </div>
                <div part="suffix" aria-hidden=${hasSuffix ? "false" : "true"}>
                    <!-- <gl-icon part="validation-marker">check</gl-icon> -->
                    <slot name="suffix">${this.suffix}</slot>
                </div>
                <div part="addons" aria-hidden=${hasSlotted ? "false" : "true"} @click=${this._handleToggleClick}>
                    <slot></slot>
                </div>
            </div>
            ${error}`;
    }

    private _handleControlClick(e: MouseEvent) {
        this.focus();
    }

    private _handleToggleClick(e: MouseEvent) {
        /* Send a change event when toggles are changed, as the observer probably wants to know about that. */
        this.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    }

    private _handleInput(e: Event) {
        this.hasUserInteracted = true;
        this.value = this._input.value;
        this[updateFormValidity]();
        // Native input event is dispatched automatically
    }

    private _handleChange(e: Event) {
        this.value = this._input.value;
        this[updateFormValidity]();
        this.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    }

    private _handleKeyDown(e: KeyboardEvent) {
        if (e.key === "Enter" && this.form) {
            this.form.requestSubmit();
        }
    }

    private _handleBlur(e: Event) {
        this.hasUserInteracted = true;
        this[updateFormValidity]();
    }
}
