/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        box-sizing: border-box;
        display: inline-flex;
        color: inherit;
        width: fit-content;
        height: var(--height);

        --cursor: pointer;
        --outline: none;
        --outline-offset: 0px;
        --height: var(--gl-input-height);
        --icon-size: var(--gl-button-icon-size);
        --padding: var(--gl-button-padding);
        --gap: var(--gl-button-internal-spacing);
        --border-radius: var(--gl-radius-xs);
        --border: 1px solid transparent;
        --hover-border: 1px solid transparent;

        --focus-color: var(--gl-focus-color);
        --focus-outline: 1px solid var(--focus-color);

        --fg: var(--base-fg, inherit);
        --bg: var(--base-bg);
    }

    button {
        all: unset;
        appearance: none;
        box-sizing: border-box;
        line-height: 1;
        font: inherit;
        font-size: inherit;
        display: flex;
        align-items: center;
        justify-content: center;
        width: 100%;

        color: var(--fg);
        background: var(--bg);
        padding: var(--padding);
        gap: var(--gap);
        border: var(--border);
        border-radius: var(--border-radius, none);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
        cursor: var(--cursor);
    }

    button.icon-only {
        width: var(--height);
    }

    gl-icon {
        font-size: var(--icon-size);
    }

    /**
     * Variants
     */

    :host([full-width]) {
        width: 100%;
    }

    :host,
    :host([variant="normal"]) {
        --base-fg: var(--gl-button-fg);
        --base-bg: var(--gl-button-bg);
        --hover-bg: var(--gl-button-hover-fg);
        --quiet-fg: var(--gl-button-quiet-fg);
        --quiet-hover-fg: var(--gl-button-quiet-hover-fg);
    }
    :host([variant="accent"]) {
        --base-fg: var(--gl-button-accent-fg);
        --base-bg: var(--gl-button-accent-bg);
        --hover-bg: var(--gl-button-accent-hover-fg);
        --quiet-fg: var(--gl-button-accent-quiet-fg);
        --quiet-hover-fg: var(--gl-button-accent-quiet-hover-fg);
    }
    :host([variant="secondary"]) {
        --base-fg: var(--gl-button-secondary-fg);
        --base-bg: var(--gl-button-secondary-bg);
        --hover-bg: var(--gl-button-secondary-hover-fg);
        --quiet-fg: var(--gl-button-secondary-quiet-fg);
        --quiet-hover-fg: var(--gl-button-secondary-quiet-hover-fg);
    }
    :host([variant="negative"]) {
        --base-fg: var(--gl-button-negative-fg);
        --base-bg: var(--gl-button-negative-bg);
        --hover-bg: var(--gl-button-negative-hover-fg);
        --quiet-fg: var(--gl-button-negative-quiet-fg);
        --quiet-hover-fg: var(--gl-button-negative-quiet-hover-fg);
    }

    :host([quiet]) {
        --base-fg: var(--quiet-fg);
        --base-bg: transparent;
        --hover-fg: var(--quiet-hover-fg);
        --hover-bg: transparent;
        --border: 1px solid var(--fg);
        --hover-border: 1px solid var(--fg);
    }
    :host([quiet]:disabled) {
        --base-fg: var(--gl-button-disabled-quiet-fg);
        --base-bg: transparent;
    }

    /*
     * Toggle buttons (for example, inside <gl-text-input>)
     */

    :host([toggle]) {
        width: auto;
        --height: auto;
        --padding: var(--gl-button-toggle-padding);
        --gl-button-icon-size: var(--gl-button-toggle-icon-size);
        --base-fg: var(--gl-button-toggle-fg);
        --base-bg: var(--gl-button-toggle-bg);
        --hover-fg: var(--gl-button-toggle-hover-fg);
        --hover-bg: var(--base-bg);
    }
    :host([toggle]:disabled) {
        --base-fg: var(--gl-button-disabled-quiet-fg);
        --base-bg: transparent;
    }
    :host([toggle][checked]) {
        --base-fg: var(--gl-button-toggle-active-fg);
        --base-bg: var(--gl-button-toggle-active-bg);
    }

    /*
     * Action buttons (for example, inside <gl-text-input>)
     */
    :host([action]) {
        width: auto;
        --height: auto;
        --padding: var(--gl-button-action-padding);
        --gl-button-icon-size: var(--gl-button-action-icon-size);
        --base-fg: var(--quiet-fg);
        --base-bg: transparent;
        --hover-fg: var(--quiet-fg);
        --hover-bg: transparent;
        --hover-border: 1px solid var(--quiet-fg);
    }
    :host([action]:disabled) {
        --base-fg: var(--gl-button-disabled-quiet-fg);
        --base-bg: transparent;
    }

    /*
     * States
     */

    :host(:not(:disabled):hover) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --border: var(--hover-border, --border);
    }

    :host(:focus-within) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --outline: var(--focus-outline);
    }

    :host(:disabled) {
        --base-fg: var(--gl-button-disabled-fg);
        --base-bg: var(--gl-button-disabled-bg);
        --cursor: default;
    }

    :host([loading]) {
        position: relative;
        --cursor: wait;
    }

    :host([loading]) slot,
    :host([loading]) gl-icon {
        visibility: hidden;
    }

    sl-spinner {
        --indicator-color: currentColor;
        position: absolute;
        font-size: 1em;
        height: 1em;
        width: 1em;
        top: calc(50% - 0.5em);
        left: calc(50% - 0.5em);
    }
`;
