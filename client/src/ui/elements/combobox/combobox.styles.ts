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
        --outline-offset: 0;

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
        display: flex;
        flex: 1;
        gap: var(--gap);
        height: var(--height);
        padding: var(--padding);
        cursor: var(--cursor);
        background: var(--bg);
        border: 1px solid transparent;
        border-bottom: var(--border-bottom, 1px solid transparent);
        border-radius: var(--border-radius, none);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
    }

    [part="control-group"] {
        display: flex;
        align-items: stretch;
    }

    [part="menu-trigger"] {
        --border-radius-left: 0;
        --outline: inherit;
    }

    [part="prefix"],
    [part="suffix"],
    [part="menu-trigger"] {
        display: flex;
        align-items: center;
    }

    [part="addons"] {
        gap: 0.15em;
        --outline: none;
    }

    [part="error"] {
        padding: var(--padding);
        color: var(--error-msg-fg);
        background: var(--error-msg-bg);
        outline: var(--error-outline);
        outline-offset: var(--outline-offset);
    }

    input,
    [part="value-display"] {
        all: unset;
        box-sizing: border-box;
        width: 100%;
        overflow-x: hidden;
        font: inherit;
        font-size: inherit;
        line-height: inherit;
        color: var(--fg);
        text-overflow: ellipsis;
        appearance: none;
        /* Note: this is still experimental, see https://caniuse.com/mdn-css_properties_field-sizing_content */
        field-sizing: content;
    }

    [part="value-display"].placeholder {
        color: var(--gl-input-placeholder-fg);
    }

    /* This lets us stack the value display and input on top of each other */
    .input-and-value {
        display: grid;
        grid-template: auto / 1fr;
        align-items: center;
        width: 100%;

        & > * {
            grid-area: 1 / 1;
        }
    }

    [part="menu-panel"] {
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        gap: var(--gl-spacing-1);
        padding: var(--gl-spacing-2);
        margin-top: var(--gl-spacing-2);
        background: var(--gl-input-bg);
        border: 1px solid transparent;
        border-radius: var(--gl-radius-s);
        --padding-block: var(--gl-spacing-2);
        --padding-inline: var(--gl-spacing-3);
    }

    .no-items {
        padding: var(--gl-spacing-2);
        color: var(--gl-input-disabled-fg);
    }

    ::slotted(gl-menu-item) {
        padding-inline: calc(var(--padding-inline) * 0.5);
    }

    /*
     * States
     */

    :host(:focus-within) {
        --outline: var(--focus-outline);
    }
    :host(:focus-within) [part="value-display"] {
        display: none;
    }
    :host(:not(:focus-within)) input {
        opacity: 0;
    }

    :host([disabled]) {
        --fg: var(--disabled-fg);
        --bg: var(--disabled-bg);
        --cursor: initial;
    }

    :host(:not([aria-expanded="true"])) [part="menu-panel"] {
        display: none;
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
