/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";
import { semanticColorNames } from "./colors";

const buttonVariants = semanticColorNames.filter((n) => n !== "ghost");

const buttonRules = buttonVariants
    .map((variant) => {
        return `
        --gl-button-${variant}-fg: var(--color-white);
        --gl-button-${variant}-bg: var(--color-${variant}-300);
        --gl-button-${variant}-hover-fg: var(--color-white);
        --gl-button-${variant}-hover-bg: var(--color-${variant}-100);
        --gl-button-${variant}-disabled-fg: var(--gl-disabled-fg);
        --gl-button-${variant}-disabled-bg: var(--color-${variant}-50);
        --gl-button-${variant}-quiet-fg: var(--color-${variant}-700);
        --gl-button-${variant}-quiet-hover-fg: var(--color-${variant}-800);
        --gl-button-${variant}-quiet-disabled-fg: var(--color-${variant}-300);
    `;
    })
    .join("\n");

export default css`
    :host,
    :root {
        /*
        <gl-button> & friends
        */
        --gl-button-padding-block: var(--gl-spacing-2);
        --gl-button-padding-inline: var(--gl-spacing-4);
        --gl-button-internal-spacing: var(--gl-input-internal-spacing);
        --gl-button-radius: var(--gl-radius-s);
        --gl-button-icon-size: 120%;
        --gl-button-focus-color: var(--gl-focus-color);
        --gl-button-focus-offset: 0px;
        --gl-button-toggle-padding: var(--gl-spacing-2);
        --gl-button-toggle-icon-size: 120%;

        ${unsafeCSS(buttonRules)};

        /* Ghost is special */
        --gl-button-ghost-fg: currentcolor;
        --gl-button-ghost-bg: transparent;
        --gl-button-ghost-hover-fg: currentcolor;
        --gl-button-ghost-hover-bg: transparent;
        --gl-button-ghost-disabled-fg: var(--gl-disabled-fg);
        --gl-button-ghost-disabled-bg: transparent;
        --gl-button-ghost-quiet-fg: currentcolor;
        --gl-button-ghost-quiet-hover-fg: currentcolor;
        --gl-button-ghost-quiet-disabled-fg: var(--gl-disabled-fg);
    }
`;
