/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: text;
        --outline-offset: 0;

        --padding: var(--input-padding);
        --gap: var(--input-internal-spacing);
        --height: var(--input-height);

        --fg: var(--input-fg);
        --bg: var(--input-bg);
        --placeholder-fg: var(--input-placeholder-fg);
        --disabled-fg: var(--input-disabled-fg);
        --disabled-bg: var(--input-disabled-bg);
        --focus-color: var(--focus-color);

        --focus-outline: 1px solid var(--focus-color);
        --error-outline: 1px solid var(--error-msg-bg, transparent);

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
    }

    [part="control"] {
        cursor: var(--cursor);

        display: flex;
        flex: 1;
        gap: var(--gap);

        height: var(--height);
        padding: var(--padding);
        border: 1px solid transparent;
        border-bottom: var(--border-bottom, 1px solid transparent);
        border-radius: var(--border-radius, none);

        background: var(--bg);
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
        --outline: none;

        gap: 0.15em;
    }

    input,
    [part="value-display"] {
        all: unset;

        overflow-x: hidden;

        box-sizing: border-box;
        width: 100%;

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
        color: var(--input-placeholder-fg);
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
        --padding-block: var(--spacing-2);
        --padding-inline: var(--spacing-3);
        --fg-base: var(--color-zinc-900);
        --bg-base: transparent;
        --fg-hover: var(--color-white);
        --bg-hover: var(--color-violet-200);
        --fg-selected: var(--color-white);
        --bg-selected: var(--color-violet-100);
        --fg-disabled: var(--color-zinc-600);
        --bg-disabled: inherit;

        display: flex;
        flex-direction: column;
        gap: var(--spacing-1);

        box-sizing: border-box;
        padding: var(--spacing-2);
        border: 1px solid transparent;
        border-radius: var(--radius-s);

        background: var(--input-bg);
    }

    .no-items {
        padding: var(--spacing-2);
        color: var(--input-disabled-fg);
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
