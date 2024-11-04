/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsFormAssociated,
    attribute,
    booleanAttribute,
    element,
    getFormValue,
    html,
    nothing,
    state,
    updateFormValue,
    type FormRestoreReason,
} from "@glimmer/lit";
import styles from "./switch.styles";

/**
 * A switch toggles a binary state on or off.
 *
 * Refs:
 * - https://open-ui.org/components/switch.explainer/
 * - https://primer.style/components/toggle-switch
 */
@element
export class GlSwitch extends IsFormAssociated(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    override role = "switch";

    /* Properties and methods compatible with <button>/<input> elements */

    @booleanAttribute()
    override autofocus = false;

    override tabIndex: number = 0;

    @state()
    private _checked: boolean = false;

    /**
     * Whether or not the switch is toggled on or off.
     */
    @booleanAttribute()
    set checked(value: boolean) {
        this._checked = value;
        this[updateFormValue]();
    }
    get checked(): boolean {
        return this._checked;
    }

    @attribute()
    defaultChecked: boolean | undefined = undefined;

    @booleanAttribute()
    required: boolean = false;

    @booleanAttribute()
    readonly = false;

    // disabled inherited from IsFormAssociated
    // name inherited from IsFormAssociated

    /* Other properties and attributes */

    @attribute()
    public checkedIcon: string | undefined = undefined;

    /* Form-related internals */

    override [getFormValue]() {
        return this.checked ? "on" : null;
    }

    override formResetCallback() {
        this.checked = this.defaultChecked ?? false;
    }

    override formStateRestoreCallback(state: string | null, reason: FormRestoreReason): void {
        this.checked = !!state;
    }

    private _dispatchChange() {
        this.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    }

    /* Element callbacks */
    override connectedCallback(): void {
        super.connectedCallback();

        this.listen("click", this._handleClick);
        this.listen("keydown", this._handleKeyDown);
    }

    private _handleClick() {
        this.focus();
    }

    /* Render & inner events */

    override render() {
        return html` <div part="control" @click=${this._handleControlClick}>
            <div part="knob-spacer"></div>
            <div part="knob">
                ${this.checkedIcon ? html`<gl-icon part="icon">${this.checkedIcon}</gl-icon>` : nothing}
            </div>
        </div>`;
    }

    private _handleControlClick() {
        if (this.disabled || this.readonly) {
            return;
        }

        this.checked = !this.checked;
        this._dispatchChange();
    }

    private _handleKeyDown(e: KeyboardEvent) {
        if (this.disabled || this.readonly) {
            return;
        }

        switch (e.key) {
            case " ":
                this.checked = !this.checked;
                this._dispatchChange();
                break;
            case "Enter":
                this.form?.requestSubmit();
                break;
            case "ArrowLeft":
                this.checked = false;
                this._dispatchChange();
                break;
            case "ArrowRight":
                this.checked = true;
                this._dispatchChange();
                break;
            default:
                break;
        }
    }
}
