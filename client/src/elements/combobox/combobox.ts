/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    HasSingleSelection,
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
    nothing,
    onReportValidity,
    query,
    state,
    updateFormValidity,
    updateFormValue,
    type FormRestoreReason,
    type PropertyValueMap,
} from "@glimmer/lit";
import "../menu";
import "../popover";
import type { GlPopover } from "../popover";
import styles from "./combobox.styles";

/**
 *
 *
 * Refs:
 * - https://spectrum.adobe.com/page/combo-box/
 * - https://react.fluentui.dev/?path=/docs/components-combobox--default
 * - https://primer.style/components/autocomplete
 * - https://www.w3.org/WAI/ARIA/apg/patterns/combobox/
 * - https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/#kbd_focus_activedescendant
 */
@element
export class GlCombobox extends HasSingleSelection(IsFormAssociated(GlimmerElement)) {
    static override styles = [...GlimmerElement.styles, styles];

    /* Properties and methods compatible with <input>/<select> elements */

    override ariaHasPopup: string | null = "listbox";

    @attribute()
    override autofocus: boolean = false;

    @attribute()
    defaultValue: string = "";

    // disabled inherited from IsFormAssociated

    @booleanAttribute()
    invalid: boolean = false;

    // name inherited from IsFormAssociated

    @attribute()
    placeholder: string | undefined = undefined;

    @booleanAttribute()
    readonly: boolean = false;

    @booleanAttribute()
    required: boolean = false;

    @state()
    private _value = "";

    @attribute({ reflect: false })
    set value(value: string) {
        this._value = value;

        this.selected = value;
        const item = this.selectedItem;
        if (item) {
            this._text = item.text ?? item.value;
        } else {
            this._text = this._value;
        }

        if (this._input) {
            this._input.value = this._text;
        }

        this[updateFormValue]();
    }
    get value(): string {
        return this._value;
    }
    public override focus() {
        this._input.focus();
    }

    /* Additional properties not found on <input>/<select> */

    /**
     * Sets the label text for the input.
     */
    @attribute()
    label?: string | undefined;

    @attribute()
    requiredIndicator: string = "*";

    @booleanAttribute()
    horizontal: boolean = false;

    @booleanAttribute()
    freeform: boolean = false;

    get open(): boolean {
        return this.ariaExpanded === "true";
    }
    set open(value: boolean) {
        const valStr = value ? "true" : "false";
        const changed = this.ariaExpanded !== valStr;
        this.ariaExpanded = valStr;
        if (changed) {
            if (!value) {
                this._popover.hidePopover();
                this.keyboardNavigationController.disable();
            } else {
                this._popover.showPopover();
                this.keyboardNavigationController.enable();
                this.keyboardNavigationController.current = this.selectedItem;
                this.keyboardNavigationController.applyFocus();
            }
        }
    }

    /* Variants */

    @booleanAttribute()
    quiet: boolean = false;

    /* Form-related internals */

    override [getFormValue]() {
        return this.value;
    }

    override [getFormValidity]() {
        if (this.freeform) {
            if (!this._input) {
                return {};
            }
            return {
                validity: this._input?.validity,
                message: this._input?.validationMessage,
                anchor: this._input,
            };
        } else {
            if (!this.required || this.selectedItem) {
                return {};
            }

            console.trace("validity", this._hasUserInteracted);
            return {
                validity: { valueMissing: true },
                message: "Please select an option",
            };
        }
    }

    override [onReportValidity](e: Event | null) {
        // Turn off user-agent popup
        e?.preventDefault();
        this._hasUserInteracted = true;
    }

    override async formResetCallback() {
        this._hasUserInteracted = false;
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

    private _slots = new SlotPresenceController(this, defaultSlot, "prefix", "suffix", "label-suffix");

    @query("input", true)
    private _input!: HTMLInputElement;

    @query("gl-popover", true)
    private _popover!: GlPopover;

    @state()
    private _text: string = "";

    @state()
    private _hasUserInteracted = false;

    /* Element callbacks */

    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("focusin", this._handleFocusIn);
        this.addEventListener("focusout", this._handleFocusOut);
    }

    override disconnectedCallback(): void {
        this.removeEventListener("focusin", this._handleFocusIn);
        this.removeEventListener("focusout", this._handleFocusOut);
        super.disconnectedCallback();
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        // Set value after first update so that it can pull the correct option's text.
        if (this.hasAttribute("value")) {
            this.value = this.getAttribute("value") ?? "";
        }
        return super.firstUpdated(_changedProperties);
    }

    /* Render & inner events */

    override render() {
        const hasLabelSuffix = this._slots.has("label-suffix");
        const hasError = this._hasUserInteracted && !this.checkValidity();
        const hasText = !!this._text;

        this.ariaLabel = this.label ?? null;

        const label = this.label
            ? html`<div part="label">
                  <label for="input">${this.label}${this.required ? this.requiredIndicator : nothing}</label>
                  ${hasLabelSuffix ? html`<div part="label-suffix"><slot name="label-suffix">20</slot></div>` : nothing}
              </div>`
            : nothing;

        const error = hasError ? html`<div part="error">${this.validationMessage}</div>` : nothing;

        return html`${label}
            <div id="control-group" part="control-group" class=${classMap({ error: hasError })}>
                <div part="control" @click=${this._handleControlClick}>
                    <div class="input-and-value">
                        <input
                            id="input"
                            type="text"
                            ?autofocus=${this.autofocus}
                            autocomplete="off"
                            aria-label=${ifDefined(this.label)}
                            ?disabled=${this.disabled}
                            name=${ifDefined(this.name)}
                            placeholder=${ifDefined(this.placeholder)}
                            ?readonly=${this.readonly}
                            ?required=${this.required}
                            @change=${this._handleTextChange}
                            @input=${this._handleTextInput}
                            @keydown=${this._handleKeyDown} />
                        <div part="value-display" class=${classMap({ placeholder: !hasText })}>
                            ${this._text || this.placeholder}
                        </div>
                    </div>
                </div>
                <gl-button
                    part="menu-trigger"
                    dropdown
                    tabindex="-1"
                    @click=${this._handleMenuTriggerClick}></gl-button>
            </div>
            <gl-popover
                popover="manual"
                anchor="control-group"
                placement="bottom-start"
                sync="width"
                tabindex="-1"
                distance="8">
                <div part="menu-panel">
                    <div class="no-items" ?hidden=${this._hasItemsAfterFiltering()}>
                        ${this.freeform ? this._value : "No items found"}
                    </div>
                    <slot></slot>
                </div>
            </gl-popover>
            ${error}`;
    }

    private _filterOptions(value: string) {
        value = value.toLowerCase();
        for (const item of this.items) {
            item.hidden = !(item.value.toLowerCase().includes(value) || item.text.toLowerCase().includes(value));
        }

        if (this.keyboardNavigationController.current?.hidden) {
            this.keyboardNavigationController.current = null;
        }

        this.requestUpdate();
    }

    private _hasItemsAfterFiltering() {
        for (const item of this.items) {
            if (!item.hidden) {
                return true;
            }
        }
        return false;
    }

    private _handleControlClick(e: MouseEvent) {
        this.focus();
    }

    private _handleMenuTriggerClick(e: MouseEvent) {
        this.focus();
        this.open = true;
    }

    private _handleTextInput(e: Event) {
        this._filterOptions(this._input.value);

        if (this.freeform) {
            this._hasUserInteracted = true;
            this.value = this._input.value;
            this[updateFormValidity]();
        }
        // Native input event is dispatched automatically
    }

    private _handleTextChange(e?: Event) {
        e?.stopPropagation();
        this._hasUserInteracted = true;

        // If a menu item matches this, then mark it as selected instead.
        for (const item of this.items) {
            if (item.text.toLowerCase() == this._input.value.toLowerCase()) {
                // This will trigger the selectedCallback() below.
                item.click();
                return;
            }
        }

        // Otherwise this is freeform input, so emit a normal change event.
        if (!this.freeform) {
            return;
        }

        this.selectedItem = null;
        this.value = this._input.value;
        this._dispatchChange();
    }

    override selectedCallback(): void {
        const selected = this.selectedItem;

        if (!selected) {
            return;
        }

        this.value = selected.value || selected.text;

        this.focus();
        this.open = false;
        this._dispatchChange();
    }

    private _dispatchChange() {
        this[updateFormValidity]();
        this.dispatchEvent(new Event("change", { bubbles: true }));
    }

    private _handleKeyDown(e: KeyboardEvent) {
        if (e.key === "ArrowDown") {
            e.preventDefault();
            this.open = true;
        }
        if (e.key == "Escape") {
            this.open = false;
        }
        if (e.key == "Enter") {
            e.preventDefault();
            if (!this.open) {
                this._handleTextChange();
            } else if (!this.freeform) {
                const kbdFocused = this.keyboardNavigationController.current ?? this.items.find((i) => !i.hidden);
                if (kbdFocused) {
                    kbdFocused.click();
                }
            }
        }
        if (e.key == "Backspace") {
            this.open = true;
        }
    }

    private _handleFocusIn = (e: FocusEvent) => {
        this.open = true;
    };

    private _handleFocusOut = (e: FocusEvent) => {
        // Don't close the menu if focus changed due to a click on a menu item
        if (
            e.relatedTarget &&
            (this.contains(e.relatedTarget as HTMLElement) || this.shadowRoot?.contains(e.relatedTarget as HTMLElement))
        ) {
            return;
        }

        this._hasUserInteracted = true;
        this[updateFormValidity]();
        this.open = false;
    };
}
