/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/base/lit";

function variantRules(variant: string) {
    return unsafeCSS(`
        --variant-fg : var(--gl-button-${variant}-fg);
        --variant-bg : var(--gl-button-${variant}-bg);
        --base-fg : var(--variant-fg);
        --base-bg : var(--variant-bg);
        --hover-fg : var(--gl-button-${variant}-hover-fg);
        --hover-bg : var(--gl-button-${variant}-hover-bg);
        --disabled-fg : var(--gl-button-${variant}-disabled-fg);
        --disabled-bg : var(--gl-button-${variant}-disabled-bg);

        --quiet-fg: var(--gl-button-${variant}-quiet-fg);
        --quiet-hover-fg : var(--gl-button-${variant}-quiet-hover-fg);
        --quiet-disabled-fg: var(--gl-button-${variant}-quiet-disabled-fg);
    `);
}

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

        --fg: var(--base-fg);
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
        --base-fg: var(--quiet-fg);
        --base-bg: transparent;
        --hover-fg: var(--quiet-hover-fg);
        --hover-bg: transparent;
        --disabled-fg: var(--quiet-disabled-fg);
        --disabled-bg: transparent;

        --border: 1px solid var(--fg);
        --hover-border: 1px solid var(--fg);
    }
    :host([quiet][variant="ghost"]) {
        --border: 1px solid transparent;
        --hover-border: 1px solid transparent;
    }

    /*
     * Toggle buttons (for example, inside <gl-text-input>)
     */

    :host([toggle]) {
        width: auto;
        --height: auto;
        --padding: var(--gl-button-toggle-padding);

        --base-fg: var(--gl-button-toggle-fg);
        --base-bg: transparent;
        --hover-fg: var(--quiet-hover-fg);
        --hover-bg: transparent;
        --disabled-fg: var(--gl-button-toggle-disabled-fg);
        --disabled-bg: transparent;

        --gl-button-icon-size: var(--gl-button-toggle-icon-size);
    }
    :host([toggle][checked]) {
        --base-fg: var(--variant-fg);
        --base-bg: var(--variant-bg);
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
        --disabled-fg: var(--quiet-disabled-fg);
        --disabled-bg: transparent;
        --hover-border: 1px solid var(--quiet-fg);
    }
    :host([action][checked]) {
        --base-fg: var(--variant-fg);
        --base-bg: var(--variant-bg);
    }

    /**
     * Dropdown buttons
     */

    :host([dropdown]) button {
        padding-inline: 0;
        width: 2em;
    }

    /*
     * States
     */

    :host(:not(:disabled):hover),
    :host(:not(:disabled).hover) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --border: var(--hover-border, --border);
    }

    :host(:focus-within) :host(.focus) {
        --fg: var(--hover-fg);
        --bg: var(--hover-bg);
        --outline: var(--focus-outline);
    }

    :host(:disabled) {
        --fg: var(--disabled-fg);
        --bg: var(--disabled-bg);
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
