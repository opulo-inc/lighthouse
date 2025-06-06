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

        --padding: var(--input-padding);
        --gap: var(--input-internal-spacing);
        --height: var(--input-height);

        --fg: var(--input-fg);
        --bg: var(--input-bg);
        --placeholder-fg: var(--input-placeholder-fg);
        --disabled-fg: var(--input-disabled-fg);
        --disabled-bg: var(--input-disabled-bg);
        --focus-color: var(--focus-color);
        --focus-outline: var(--focus-outline);
        --error-outline: var(--error-outline);

        overflow-x: hidden;
        display: block;
        flex: 1;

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

    [part="control"] {
        cursor: var(--cursor);

        overflow: hidden;
        display: flex;
        gap: var(--gap);
        align-items: center;

        width: 100%;
        height: var(--height);
        padding: var(--padding);
        border: 1px solid transparent;
        border-bottom: var(--border-bottom, 1px solid transparent);
        border-radius: var(--border-radius, none);

        background: var(--bg);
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

    [part="input-container"] {
        overflow-x: hidden;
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

    :host([quiet]) {
        --bg: transparent;
        --border-bottom: 1px solid var(--input-fg);
        --focus-outline: none;
    }

    :host([quiet]:focus-within) {
        --border-bottom: 1px solid var(--focus-color);
    }
`;
