/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";

function variantRules(variant: string) {
    return unsafeCSS(`
        --variant-fg : var(--button-${variant}-fg);
        --variant-bg : var(--button-${variant}-bg);
        --base-fg : var(--variant-fg);
        --base-bg : var(--variant-bg);
        --hover-fg : var(--button-${variant}-hover-fg);
        --hover-bg : var(--button-${variant}-hover-bg);
        --disabled-fg : var(--button-${variant}-disabled-fg);
        --disabled-bg : var(--button-${variant}-disabled-bg);

        --quiet-fg: var(--button-${variant}-quiet-fg);
        --quiet-hover-fg : var(--button-${variant}-quiet-hover-fg);
        --quiet-disabled-fg: var(--button-${variant}-quiet-disabled-fg);
    `);
}

export default css`
    :host {
        --cursor: pointer;
        --height: var(--input-height);
        --icon-size: var(--button-icon-size);
        --padding-block: var(--button-padding-block);
        --padding-inline: var(--button-padding-inline);
        --padding: var(--padding-block) var(--padding-inline);
        --gap: var(--button-internal-spacing);

        --border-radius-left: var(--button-radius, 0);
        --border-radius-right: var(--button-radius, 0);
        --border: 1px solid transparent;

        --outline: none;
        --outline-offset: var(--button-focus-offset);

        --hover-border: 1px solid transparent;
        --focus-color: var(--button-focus-color);
        --focus-outline: 1px solid var(--focus-color);

        --fg: var(--base-fg);
        --bg: var(--base-bg);

        user-select: none;

        display: inline-flex;

        box-sizing: border-box;
        width: fit-content;
        height: var(--height);
        border: var(--border);
        border-radius: var(--border-radius-left) var(--border-radius-right) var(--border-radius-right)
            var(--border-radius-left);

        color: inherit;

        background: var(--bg);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
    }

    button {
        all: unset;

        cursor: var(--cursor);

        display: flex;
        gap: var(--gap);
        align-items: center;
        justify-content: center;

        box-sizing: border-box;
        width: 100%;
        padding: var(--padding);

        font: inherit;
        font-size: inherit;
        line-height: 1;
        color: var(--fg);
        text-align: center;

        appearance: none;
    }

    button.icon-only {
        width: var(--height);
    }

    gl-icon {
        font-size: var(--icon-size);
    }

    gl-icon[spin] {
        --indicator-color: currentcolor;

        position: absolute;
        top: calc(50% - 0.5em);
        left: calc(50% - 0.5em);

        width: 1em;
        height: 1em;

        font-size: 1em;
    }

    /**
     * Variants
     */

    :host([thin]) {
        --height: auto;
        --padding: 0;
    }

    :host([full-width]) {
        width: 100%;
    }

    :host([full-width]) button.icon-only {
        width: 100%;
    }

    :host,
    :host([variant="primary"]) {
        ${variantRules("primary")};
    }
    :host([variant="secondary"]) {
        ${variantRules("secondary")};
    }
    :host([variant="accent"]) {
        ${variantRules("accent")};
    }
    :host([variant="danger"]) {
        ${variantRules("danger")};
    }
    :host([variant="success"]) {
        ${variantRules("success")};
    }
    :host([variant="ghost"]) {
        ${variantRules("ghost")};
    }

    :host([quiet]) {
        --base-fg: var(--quiet-fg, white);
        --base-bg: transparent;
        --hover-fg: var(--quiet-hover-fg, white);
        --hover-bg: transparent;
        --disabled-fg: var(--quiet-disabled-fg, white);
        --disabled-bg: transparent;

        --border: 1px solid var(--fg);
        --hover-border: 1px solid var(--fg);
    }
    :host([quiet][variant="ghost"]) {
        --border: 1px solid transparent;
        --hover-border: 1px solid transparent;
    }

    /*
     * Toggle and action buttons
     *
     * [toggle] and [action] buttons are mostly used inside of <gl-text-input> to allow denser, fancier
     * controls, like VSCode's search box. Toggles can be turned on and off (via [checked]) while
     * actions should typically invoke some behavior (like refreshing the field).
     *
     * Toggles and actions mostly look alike, however, actions are slightly different and look closer
     * to standard quiet buttons to make sure they look distinct when mixed with toggles.
     *
     */

    :host([toggle]),
    :host([action]) {
        --height: auto;
        --padding: var(--button-toggle-padding);
        --icon-size: var(--button-toggle-icon-size);
        --base-bg: transparent;
        --hover-bg: transparent;
        --disabled-bg: transparent;

        width: auto;
    }
    :host([toggle][checked]),
    :host([action][checked]) {
        --base-fg: var(--variant-fg, white);
        --base-bg: var(--variant-bg, transparent);
        --hover-bg: var(--variant-bg, transparent);
    }

    :host([toggle]) {
        --base-fg: var(--button-secondary-fg);
        --hover-fg: var(--quiet-hover-fg, white);
        --disabled-fg: var(--button-secondary-disabled-fg);
    }

    :host([action]) {
        --base-fg: var(--quiet-fg, white);
        --hover-fg: var(--quiet-fg, white);
        --disabled-fg: var(--quiet-disabled-fg, white);
        --hover-border: 1px solid var(--quiet-fg, white);
    }

    /**
     * Dropdown buttons
     */

    :host([dropdown]) button {
        --icon-size: 150%;

        width: 2em;
        padding-inline: 0;
    }

    /*
     * States
     */

    :host(:not(:disabled):hover),
    :host(:not(:disabled).hover) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --border: var(--hover-border, var(--border));

        z-index: 1;
    }

    :host(:focus-within),
    :host(.focus) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --outline: var(--focus-outline);

        z-index: 2;
    }

    :host(:disabled) {
        --fg: var(--disabled-fg);
        --bg: var(--disabled-bg);
        --cursor: default;
    }

    :host([loading]) {
        --cursor: wait;

        position: relative;
    }

    :host([loading]) slot,
    :host([loading]) gl-icon:not([spin]) {
        visibility: hidden;
    }
`;
