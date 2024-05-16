/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Form control for text-based input.
 *
 * Based on work from vscode-elements and shoelace
 *
 * See:
 * - https://github.com/vscode-elements/elements/blob/822f1c29cb746e3169d75dd83476527ad6eb2fbc/src/vscode-button/vscode-button.ts
 */

import {
    IsFormAssociated,
    classMap,
    customElement,
    getFormValue,
    html,
    ifDefined,
    live,
    nothing,
    property,
    query,
} from "@glimmer/base/lit";
import { SlotPresenceController, defaultSlot } from "@glimmer/base/lit/has-slot";
import { GlimmerElement } from "@glimmer/ui/internals";
import type { SemanticColorName } from "@glimmer/ui/internals/design-tokens";
import "../shoelace";
import styles from "./button.styles";

@customElement("gl-button")
export class GlButton extends IsFormAssociated(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    /* Properties and methods compatible with <button> elements */

    @property({ type: Boolean, reflect: true })
    override autofocus = false;

    @property({ reflect: true })
    override role = "button";

    @property({ reflect: true })
    type: "submit" | "reset" | "button" = "button";

    @property()
    value = "";

    // disabled inherited from IsFormAssociated
    // name inherited from IsFormAssociated

    /**
     * Marks the element as inert, preventing user interaction.
     *
     * MDN: https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/inert
     */
    @property({ type: Boolean, reflect: true })
    override inert: boolean = false;

    override click() {
        this._button.click();
    }

    override focus() {
        this._button.focus();
    }

    override blur() {
        this._button.blur();
    }

    /* Additional properties not found on <button> */

    /**
     * The variant is used to change the button's appearance and annotate its purpose.
     */
    @property({ type: String, reflect: true })
    variant: SemanticColorName = "primary";

    /**
     * Mark this button as quiet
     *
     * Quiet buttons are similar to "outline" buttons in several design systems, they have a more subdued appearance and
     * are used when you don't necessarily need to call attention to a button.
     */
    @property({ type: Boolean, reflect: true })
    quiet: boolean = false;

    /**
     * Mark this button as an action button
     *
     * Action buttons are similar to toggle buttons in that they're intended to be used as part of
     * other controls (such as with a `<gl-text-input>`), but act as more typical buttons than toggles.
     *
     */
    @property({ type: Boolean, reflect: true })
    action: boolean = false;

    /**
     * Mark this button as a toggle button.
     *
     * Toggle buttons are meant to be used as part of other controls (such as with `<gl-text-input>`) to modify the
     * overall behavior. Think of the case-sensitive and regex toggles in VSCode's search box.
     *
     * The state of the toggle is exposed through the `checked` attribute.
     */
    @property({ type: Boolean, reflect: true })
    toggle: boolean = false;

    /**
     * Whether or not the button is toggled on or off.
     */
    @property({ type: Boolean, reflect: true })
    checked: boolean = false;

    /**
     * An icon to display inside the button.
     *
     * This icon is show *before* any text inside the button.
     */
    @property()
    icon: string | undefined = undefined;

    /**
     * An icon to display inside the button, *after* any text inside the button.
     */
    @property({ attribute: "trailing-icon" })
    trialingIcon: string | undefined = undefined;

    /**
     * Mark this button as loading.
     *
     * Loading buttons show a spinning indicator to the user and also prevent
     * interaction.
     */
    @property({ type: Boolean, reflect: true })
    loading: boolean = false;

    /**
     * Mark this button as a dropdown indicator
     *
     * This attribute automatically sets the appropriate icon and styles. This
     * is generally used inside of a `<gl-button-group split>`.
     */
    @property({ type: Boolean, reflect: true })
    dropdown: boolean = false;

    /**
     * Makes the button fill up the full width of its parent element.
     */
    @property({ type: Boolean, attribute: "full-width", reflect: true })
    fullWidth: boolean = false;

    /* Form-related internals */

    override [getFormValue]() {
        return this.value;
    }

    /* Private state and properties */

    private _slots = new SlotPresenceController(this, defaultSlot);

    @query("button", true)
    private _button!: HTMLButtonElement;

    /* Render & inner events */

    override render() {
        if (this.dropdown) {
            this.icon = "keyboard_arrow_down";
        }

        const icon = this.icon ? html`<gl-icon>${this.icon}</gl-icon>` : nothing;
        const trailingIcon = this.trialingIcon ? html`<gl-icon>${this.trialingIcon}</gl-icon>` : nothing;
        const iconOnly = (icon || trailingIcon) && !this._slots.has();

        const spinner = this.loading ? html`<sl-spinner></sl-spinner>` : nothing;

        return html`<button
            class=${classMap({ "icon-only": iconOnly })}
            name=${ifDefined(this.name)}
            type=${this.type}
            ?autofocus=${this.autofocus}
            ?disabled=${this.disabled}
            .value="${live(this.value)}"
            @click=${this._handleClick}>
            ${icon}
            <slot></slot>
            ${trailingIcon} ${spinner}
        </button>`;
    }

    private _invoke(e: MouseEvent | KeyboardEvent | undefined) {
        if (this.loading || this.inert || this.disabled) {
            e?.preventDefault();
            e?.stopPropagation();
            return;
        }

        if (this.toggle) {
            this.checked = !this.checked;
            this.value = this.checked ? "true" : "false";
        }

        if (this.type == "submit") {
            /* Note, due to https://github.com/WICG/webcomponents/issues/814,
               it's not easily possible to pass along the button name and value
               with requestSubmit() */
            this.form?.requestSubmit();
        }
        if (this.type == "reset") {
            this.form?.reset();
        }
    }

    private _handleClick(e: MouseEvent) {
        this._invoke(e);
    }
}
