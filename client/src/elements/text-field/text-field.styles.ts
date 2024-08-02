/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: text;
        --outline-offset: -1px;

        --padding: var(--gl-input-padding);
        --gap: var(--gl-input-internal-spacing);
        --height: var(--gl-input-height);

        --fg: var(--gl-input-fg);
        --bg: var(--gl-input-bg);
        --placeholder-fg: var(--gl-input-placeholder-fg);
        --disabled-fg: var(--gl-input-disabled-fg);
        --disabled-bg: var(--gl-input-disabled-bg);
        --error-msg-fg: var(--gl-input-error-msg-fg);
        --error-msg-bg: var(--gl-input-error-msg-bg);
        --focus-color: var(--gl-focus-color);
        --focus-outline: 1px solid var(--focus-color);
        --error-outline: 1px solid var(--error-msg-bg);

        display: block;
        box-sizing: border-box;
        color: inherit;
    }

    [part][aria-hidden="true"] {
        display: none;
    }

    [part="prefix"],
    [part="suffix"] {
        user-select: none;
        color: var(--color-zinc-600);
    }

    [part="label"] {
        display: flex;
    }

    [part="label-suffix"] {
        margin-inline-start: auto;
    }

    [part="control"] {
        cursor: var(--cursor);

        overflow: hidden;
        display: flex;
        gap: var(--gap);
        align-items: center;

        width: 100%;
        height: var(--height);
        padding: var(--padding);

        background: var(--bg);
        border: 1px solid transparent;
        border-bottom: var(--border-bottom, 1px solid transparent);
        border-radius: var(--border-radius, none);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
    }

    [part="prefix"],
    [part="suffix"],
    [part="addons"] {
        display: flex;
        flex: 0;
        align-items: center;
    }

    [part="addons"] {
        --outline: none;

        gap: 0.15em;
    }

    [part="error"] {
        padding: var(--padding);
        color: var(--error-msg-fg);
        background: var(--error-msg-bg);
    }

    [part="input-container"] {
        overflow: hidden;
        flex: 1;
    }

    input {
        all: unset;

        overflow-x: hidden;

        box-sizing: border-box;
        width: auto;
        max-width: 100%;

        font: inherit;
        font-size: inherit;
        line-height: inherit;
        color: var(--fg);
        text-overflow: ellipsis;

        appearance: none;

        /* Note: this is still experimental, see https://caniuse.com/mdn-css_properties_field-sizing_content */
        field-sizing: content;
    }

    /* Hide the built-in number spinner */
    input[type="number"]::-webkit-outer-spin-button,
    input[type="number"]::-webkit-inner-spin-button {
        display: none;
        -webkit-appearance: none;
    }
    input[type="number"] {
        -moz-appearance: textfield;
    }

    /*
     * States
     */

    :host(:focus-within) {
        --outline: var(--focus-outline);
    }

    :host(:focus-within) [part="unit"] {
        display: none;
    }

    :host([disabled]) {
        --fg: var(--disabled-fg);
        --bg: var(--disabled-bg);
        --cursor: initial;
    }

    .error {
        --outline: var(--error-outline);
    }

    /*
     * Variants
     */

    :host([horizontal]) {
        display: flex;
        gap: var(--gl-input-internal-spacing);
        align-items: baseline;
    }

    :host([horizontal]) [part="control"] {
        flex: 1;
    }

    :host([quiet]) {
        --bg: transparent;
        --border-bottom: 1px solid var(--gl-input-fg);
        --focus-outline: none;
    }

    :host([quiet]:focus-within) {
        --border-bottom: 1px solid var(--focus-color);
    }
`;
