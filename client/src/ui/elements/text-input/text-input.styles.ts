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
        color: var(--fg);
        --fg: currentColor;
        --bg: #222;
        --padding: 2px 8px;
        --gap: 6px;
        --cursor: text;
        --focus-color: cyan;
        --focus-outline: 1px solid var(--focus-color);
        --outline-offset: -1px;
        --disabled-fg: #999;
        --disabled-bg: #222;
        --error-color: red;
        --error-outline: 1px solid var(--error-color);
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
        background: var(--bg);
        display: flex;
        padding: var(--padding);
        gap: var(--gap);
        border-bottom: var(--border-bottom, none);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
        cursor: var(--cursor);
    }

    [part="prefix"],
    [part="suffix"] {
        display: flex;
        align-items: center;
    }

    [part="error"] {
        background: var(--error-color);
        padding: var(--padding);
    }

    input {
        all: unset;
        appearance: none;
        /* Note: this is still experimental, see https://caniuse.com/mdn-css_properties_field-sizing_content */
        field-sizing: content;
        width: 100%;
        line-height: inherit;
        font: inherit;
        overflow-x: hidden;
        text-overflow: ellipsis;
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
        --border-bottom: 1px solid white;
        --focus-outline: none;
    }

    :host([quiet]:focus-within) {
        --border-bottom: 1px solid var(--focus-color);
    }
`;
