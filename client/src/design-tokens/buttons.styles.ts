/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";
import { semanticColorNames } from "./colors";

const buttonVariants = semanticColorNames.filter((n) => n !== "ghost");

const variantRules = buttonVariants
    .map((variant) => {
        return `
        --button-${variant}-fg: var(--color-white);
        --button-${variant}-bg: var(--color-${variant}-300);
        --button-${variant}-hover-fg: var(--color-white);
        --button-${variant}-hover-bg: var(--color-${variant}-100);
        --button-${variant}-disabled-fg: var(--disabled-fg);
        --button-${variant}-disabled-bg: var(--color-${variant}-50);
        --button-${variant}-quiet-fg: var(--color-${variant}-700);
        --button-${variant}-quiet-hover-fg: var(--color-${variant}-800);
        --button-${variant}-quiet-disabled-fg: var(--color-${variant}-300);
    `;
    })
    .join("\n");

export default css`
    :host,
    :root {
        /*
        <gl-button> & friends
        */
        --button-padding-block: var(--spacing-2);
        --button-padding-inline: var(--spacing-4);
        --button-internal-spacing: var(--input-internal-spacing);
        --button-radius: var(--radius-s);
        --button-icon-size: 120%;
        --button-focus-color: var(--focus-color);
        --button-focus-offset: 0px;
        --button-toggle-padding: var(--spacing-2);
        --button-toggle-icon-size: 120%;

        ${unsafeCSS(variantRules)};

        /* Ghost is special */
        --button-ghost-fg: currentcolor;
        --button-ghost-bg: transparent;
        --button-ghost-hover-fg: currentcolor;
        --button-ghost-hover-bg: transparent;
        --button-ghost-disabled-fg: var(--disabled-fg);
        --button-ghost-disabled-bg: transparent;
        --button-ghost-quiet-fg: currentcolor;
        --button-ghost-quiet-hover-fg: currentcolor;
        --button-ghost-quiet-disabled-fg: var(--disabled-fg);
    }
`;
