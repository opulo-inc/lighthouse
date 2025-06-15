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

import type { SemanticColorName } from "@glimmer/design-tokens";
import { GlimmerElement } from "@glimmer/elements/base";
import {
    IsFormAssociated,
    SlotPresenceController,
    attribute,
    booleanAttribute,
    classMap,
    defaultSlot,
    element,
    getFormValue,
    html,
    ifDefined,
    live,
    nothing,
    query,
} from "@glimmer/lit";
import { IsInvoker } from "@glimmer/lit/invokers";
import { ButtonClickEvent } from "./button.events";
import styles from "./button.styles";

@element
export class GlButton extends IsInvoker(IsFormAssociated(GlimmerElement)) {
    static override styles = [...GlimmerElement.styles, styles];

    /* Properties and methods compatible with <button> elements */

    @booleanAttribute()
    override autofocus = false;

    @attribute()
    override role = "button";

    @attribute()
    type: "submit" | "reset" | "button" = "button";

    @attribute()
    value = "";

    // disabled inherited from IsFormAssociated
    // name inherited from IsFormAssociated

    /**
     * Marks the element as inert, preventing user interaction.
     *
     * MDN: https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/inert
     */
    @booleanAttribute()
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
    @attribute()
    variant: SemanticColorName = "primary";

    /**
     * Mark this button as quiet
     *
     * Quiet buttons are similar to "outline" buttons in several design systems, they have a more subdued appearance and
     * are used when you don't necessarily need to call attention to a button.
     */
    @booleanAttribute()
    quiet: boolean = false;

    /**
     * Mark this button as an action button
     *
     * Action buttons are similar to toggle buttons in that they're intended to be used as part of
     * other controls (such as with a `<gl-text-input>`), but act as more typical buttons than toggles.
     *
     */
    @booleanAttribute()
    action: boolean = false;

    /**
     * Mark this button as a toggle button.
     *
     * Toggle buttons are meant to be used as part of other controls (such as with `<gl-text-input>`) to modify the
     * overall behavior. Think of the case-sensitive and regex toggles in VSCode's search box.
     *
     * The state of the toggle is exposed through the `checked` attribute.
     */
    @booleanAttribute()
    toggle: boolean = false;

    /**
     * Whether or not the button is toggled on or off.
     */
    @booleanAttribute()
    checked: boolean = false;

    /**
     * An icon to display inside the button.
     *
     * This icon is show *before* any text inside the button.
     */
    @attribute()
    icon: string | undefined = undefined;

    /**
     * An icon to display inside the button when it's checked.
     *
     * Shown in place of the normal icon.
     */
    @attribute()
    checkedIcon: string | undefined = undefined;

    /**
     * An icon to display inside the button, *after* any text inside the button.
     */
    @attribute()
    trailingIcon: string | undefined = undefined;

    /**
     * An icon to display inside the button, *after* any text inside the button, when it's checked.
     *
     * Shown in place of the trailing icon.
     */
    @attribute()
    checkedTrailingIcon: string | undefined = undefined;

    /**
     * Mark this button as loading.
     *
     * Loading buttons show a spinning indicator to the user and also prevent
     * interaction.
     */
    @booleanAttribute()
    loading: boolean = false;

    /**
     * Mark this button as a dropdown indicator
     *
     * This attribute automatically sets the appropriate icon and styles. This
     * is generally used inside of a `<gl-button-group split>`.
     */
    @booleanAttribute()
    dropdown: boolean = false;

    /**
     * Makes the button fill up the full width of its parent element.
     */
    @booleanAttribute()
    fullWidth: boolean = false;

    /**
     * Removes the button's explicit height, allowing it to fit in to narrower
     * spaces
     */
    @booleanAttribute()
    thin: boolean = false;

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

        const iconName = this.checked ? (this.checkedIcon ?? this.icon) : this.icon;
        const icon = iconName ? html`<gl-icon>${iconName}</gl-icon>` : nothing;
        const trailingIconName = this.checked ? (this.checkedTrailingIcon ?? this.trailingIcon) : this.trailingIcon;
        const trailingIcon = trailingIconName ? html`<gl-icon>${trailingIconName}</gl-icon>` : nothing;
        const iconOnly = (icon || trailingIcon) && !this._slots.has();

        const spinner = this.loading ? html`<gl-icon spin></gl-icon>` : nothing;

        return html`<button
            part="base"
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

    private _invoke(e: MouseEvent | KeyboardEvent | undefined): boolean {
        if (this.loading || this.inert || this.disabled) {
            e?.preventDefault();
            e?.stopPropagation();
            return false;
        }

        if (this.toggle) {
            this.checked = !this.checked;
            this.value = this.checked ? "true" : "false";
            return true;
        }

        if (this.type == "submit") {
            /* Note, due to https://github.com/WICG/webcomponents/issues/814,
               it's not easily possible to pass along the button name and value
               with requestSubmit() */
            this.form?.requestSubmit();
            return true;
        }

        if (this.type == "reset") {
            this.form?.reset();
            return true;
        }

        return true;
    }

    private _handleClick(e: MouseEvent) {
        if (this._invoke(e)) {
            this.dispatchEvent(new ButtonClickEvent(this));
        }
    }
}
