/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsFormAssociated,
    SlotPresenceController,
    attribute,
    booleanAttribute,
    element,
    getFormValue,
    html,
    state,
    updateFormValue,
    type FormRestoreReason,
} from "@glimmer/lit";
import { renderFieldLabel } from "../text-field/helpers";
import styles from "./switch.styles";

@element
export class GlSwitch extends IsFormAssociated(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    /* Properties and methods compatible with <button>/<input> elements */

    @booleanAttribute()
    override autofocus = false;

    @attribute()
    override role = "switch";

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
        this.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    }
    get checked(): boolean {
        return this._checked;
    }

    @attribute()
    defaultChecked: boolean | undefined = undefined;

    @booleanAttribute()
    required: boolean = false;

    // disabled inherited from IsFormAssociated
    // name inherited from IsFormAssociated

    /* Additional properties */

    @attribute()
    label?: string | undefined;

    @attribute()
    requiredIndicator?: string;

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

    /* Element callbacks */
    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("click", this._handleClick);
        this.addEventListener("keydown", this._handleKeyDown);
    }
    override disconnectedCallback(): void {
        this.removeEventListener("click", this._handleClick);
        this.removeEventListener("keydown", this._handleKeyDown);
        super.disconnectedCallback();
    }

    private _handleClick = () => {
        this.focus();
    };

    /* Render & inner events */

    private _slots = new SlotPresenceController(this, "label-suffix");

    override render() {
        const label = renderFieldLabel(this, this._slots);

        return html`${label}
            <div part="spacer"></div>
            <div part="control" @click=${this._handleControlClick}>
                <div part="actuator-spacer"></div>
                <div part="actuator"></div>
            </div>`;
    }

    private _handleControlClick() {
        if (!this.disabled) {
            this.checked = !this.checked;
        }
    }

    private _handleKeyDown = (e: KeyboardEvent) => {
        if (this.disabled) {
            return;
        }

        switch (e.key) {
            case " ":
                this.checked = !this.checked;
                break;
            case "Enter":
                this.form?.requestSubmit();
                break;
            case "ArrowLeft":
                this.checked = false;
                break;
            case "ArrowRight":
                this.checked = true;
                break;
            default:
                break;
        }
    };
}
