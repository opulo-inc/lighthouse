/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: block;
        color: inherit;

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
    }

    [part][aria-hidden="true"] {
        display: none;
    }

    [part="prefix"],
    [part="suffix"] {
        user-select: none;
    }

    [part="label"] {
        display: flex;
    }

    [part="label-suffix"] {
        margin-inline-start: auto;
    }

    [part="control"] {
        height: var(--height);
        background: var(--bg);
        display: flex;
        padding: var(--padding);
        gap: var(--gap);
        border: 1px solid transparent;
        border-bottom: var(--border-bottom, 1px solid transparent);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
        cursor: var(--cursor);
    }

    [part="prefix"],
    [part="suffix"],
    [part="addons"] {
        display: flex;
        align-items: center;
    }

    [part="addons"] {
        gap: 0.15em;
        --outline: none;
    }

    [part="error"] {
        color: var(--error-msg-fg);
        background: var(--error-msg-bg);
        padding: var(--padding);
    }

    input {
        all: unset;
        appearance: none;
        box-sizing: border-box;
        color: var(--fg);
        /* Note: this is still experimental, see https://caniuse.com/mdn-css_properties_field-sizing_content */
        field-sizing: content;
        width: 100%;
        font: inherit;
        line-height: inherit;
        font-size: inherit;
        overflow-x: hidden;
        text-overflow: ellipsis;
    }

    /* Hide the built-in number spinner */
    input[type="number"]::-webkit-outer-spin-button,
    input[type="number"]::-webkit-inner-spin-button {
        -webkit-appearance: none;
        display: none;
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
        align-items: baseline;
        gap: var(--gl-input-internal-spacing);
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
