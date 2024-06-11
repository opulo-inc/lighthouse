/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";
import colorsStyles from "./colors.styles";

/**
 * Global design tokens.
 */

const typography = css`
    :host,
    :root {
        /*
        Typography
        */
        --gl-font-serif: Constantia, "Lucida Bright", Lucidabright, "Lucida Serif", Lucida, "DejaVu Serif",
            "Bitstream Vera Serif", "Liberation Serif", Georgia, serif;
        --gl-font-sans: "Inter", "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";
        --gl-font-mono: "IBM Plex Mono", ui-monospace, "Cascadia Code", "Source Code Pro", Menlo, Consolas,
            "DejaVu Sans Mono", monospace;
        --gl-font-decorative: Figtree, "Roboto", BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif,
            "Apple Color Emoji", "Segoe UI Emoji", "Segoe UI Symbol";

        --gl-font-size-2xs: 0.625rem; /* 10px */
        --gl-font-size-xs: 0.75rem; /* 12px */
        --gl-font-size-s: 0.875rem; /* 14px */
        --gl-font-size-m: 1rem; /* 1rem = 16px */
        --gl-font-size-l: 1.25rem; /* 20px */
        --gl-font-size-xl: 1.5rem; /* 24px */
        --gl-font-size-2xl: 2.25rem; /* 36px */
        --gl-font-size-3xl: 3rem; /* 48px */
        --gl-font-size-4xl: 4.5rem; /* 72px */

        --gl-font-weight-light: 300;
        --gl-font-weight-normal: 400;
        --gl-font-weight-semibold: 500;
        --gl-font-weight-bold: 700;

        --gl-line-height-xs: 1;
        --gl-line-height-s: 1.25;
        --gl-line-height-m: 1.4;
        --gl-line-height-l: 1.6;
        --gl-line-height-xl: 2;

        --gl-letter-spacing-xs: -0.03em;
        --gl-letter-spacing-s: -0.015em;
        --gl-letter-spacing-m: normal;
        --gl-letter-spacing-l: 0.075em;
        --gl-letter-spacing-xl: 0.15em;

        font-family: var(--gl-font-sans);
        font-size: var(--gl-font-size-m);
        font-weight: var(--gl-font-weight-normal);
        line-height: var(--gl-line-height-m);
        letter-spacing: var(--gl-letter-spacing-m);
    }
`;

const spacing = css`
    :host,
    :root {
        /*
        Spacing
        */
        --gl-spacing-0: 0;
        --gl-spacing-1: 0.125rem;
        --gl-spacing-2: 0.25rem;
        --gl-spacing-3: 0.5rem;
        --gl-spacing-4: 0.75rem;
        --gl-spacing-5: 1rem;
        --gl-spacing-6: 1.25rem;
        --gl-spacing-7: 1.75rem;
        --gl-spacing-8: 2.25rem;
        --gl-spacing-9: 3rem;
        --gl-spacing-10: 4.5rem;
    }
`;

const animation = css`
    :host,
    :root {
        /*
        Duration
        */
        --gl-duration-xs: 50ms;
        --gl-duration-s: 150ms;
        --gl-duration-m: 250ms;
        --gl-duration-l: 500ms;
        --gl-duration-xl: 1000ms;
    }
`;

const radius = css`
    :host,
    :root {
        /*
        Border radius
        */
        --gl-radius-none: 0;
        --gl-radius-s: 0.1875rem;
        --gl-radius-m: 0.25rem;
        --gl-radius-l: 0.5rem;
        --gl-radius-xl: 1rem;
        --gl-radius-circle: 50%;
        --gl-radius-pill: 9999px;
    }
`;

const globalColors = css`
    :host,
    :root {
        /*
        Global colors
        */
        --gl-bg: var(--color-black);
        --gl-fg: var(--color-white);
        --gl-error-color: var(--color-rose-500);
        --gl-disabled-fg: var(--color-zinc-600);
        --gl-disabled-bg: var(--color-zinc-50);

        --gl-focus-color: var(--color-violet-600);
        --gl-focus-outline: 1px solid var(--gl-focus-color);
        --gl-kbd-focus-color: var(--color-cyan-600);
        --gl-kbd-focus-outline: 1px solid var(--gl-kbd-focus-color);
    }
`;

const inputs = css`
    :host,
    :root {
        /*
        <gl-text-field> & friends
        */
        --gl-input-height: 2.25rem;
        --gl-input-padding: var(--gl-spacing-2) var(--gl-spacing-2);
        --gl-input-internal-spacing: var(--gl-spacing-3);

        --gl-input-fg: var(--gl-fg);
        --gl-input-bg: var(--color-black);
        --gl-input-placeholder-fg: var(--color-gray-600);
        --gl-input-disabled-fg: var(--gl-disabled-fg);
        --gl-input-disabled-bg: var(--gl-disabled-bg);
        --gl-input-error-msg-fg: white;
        --gl-input-error-msg-bg: var(--gl-error-color);
    }
`;

const buttonVariants = ["primary", "secondary", "accent", "danger", "success"];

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

const buttons = css`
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

const shell = css`
    :host,
    :root {
        /*
        <gl-shell>, <gl-activity-bar>, <gl-title-bar>, <gl-status-bar> & friends
        */

        --gl-title-bar-height: 2.5rem;
        --gl-title-bar-title-fg: var(--color-violet-600);
        --gl-status-bar-height: 2rem;
        --gl-shell-bg: var(--color-zinc-100);
        --gl-shell-main-bg: #101010;
        --gl-activity-bar-item-size: 3.25rem;
        --gl-status-bar-bg: var(--color-zinc-100);
    }
`;

const message = css`
    :host,
    :root {
        /*
        <gl-message>
        */

        --gl-message-bg: var(--color-zinc-200);
        --gl-message-fg: var(--color-white);
        --gl-message-padding: var(--gl-spacing-5);
        --gl-message-radius: var(--gl-radius-m);
    }
`;

const shoelaceOverrides = css`
    :host,
    :root {
        /*
        Overrides for Shoelace's design tokens.
        See: https://shoelace.style/tokens
        */
        --sl-font-sans: var(--gl-font-sans);
        --sl-font-serif: var(--gl-font-serif);
        --sl-font-mono: var(--gl-font-mono);
        --sl-font-size-small: var(--gl-font-size-s);
        --sl-font-size-medium: var(--gl-font-size-m);
        --sl-font-size-large: var(--gl-font-size-l);
        --sl-letter-spacing-normal: var(--gl-letter-spacing-m);

        // Note: intentionally shifted
        --sl-color-primary-50: var(--color-primary-50);
        --sl-color-primary-100: var(--color-primary-100);
        --sl-color-primary-200: var(--color-primary-200);
        --sl-color-primary-300: var(--color-primary-300);
        --sl-color-primary-400: var(--color-primary-400);
        --sl-color-primary-500: var(--color-primary-500);
        --sl-color-primary-600: var(--color-primary-600);
        --sl-color-primary-700: var(--color-primary-700);
        --sl-color-primary-800: var(--color-primary-800);
        --sl-color-primary-900: var(--color-primary-900);
        --sl-color-primary-950: var(--color-primary-950);

        --sl-panel-background-color: black;

        --sl-input-height-medium: var(--gl-input-height);
        --sl-input-color: var(--gl-input-fg);
        --sl-input-background-color: var(--gl-input-bg);
        --sl-input-color-hover: var(--gl-input-hover-fg, var(--gl-input-fg));
        --sl-input-background-color-hover: var(--gl-input-hover-bg, var(--gl-input-bg));
        --sl-input-color-focus: var(--gl-input-focus-fg, var(--gl-input-fg));
        --sl-input-background-color-focus: var(--gl-input-focus-bg, var(--gl-input-bg));
        --sl-input-color-disabled: var(--gl-input-disabled-fg, var(--gl-disabled-fg));
        --sl-input-background-color-disabled: var(--gl-input-focus-bg, var(--gl-disabled-bg));
        --sl-input-border-color: transparent;
        --sl-input-border-color-hover: transparent;
        --sl-input-border-color-focus: transparent;
        --sl-input-border-color-disabled: transparent;
        --sl-input-label-color: var(--gl-input-fg);
        --sl-input-icon-color: var(--gl-input-fg);
        --sl-input-icon-color-hover: var(--gl-input-hover-fg, var(--gl-input-fg));
        --sl-input-icon-color-focus: var(--gl-input-focus-fg, var(--gl-input-fg));
        --sl-input-placeholder-color: var(--gl-input-placeholder-fg, var(--gl-input-fg));
        --sl-input-placeholder-color-disabled: var(--gl-input-placeholder-fg, var(--gl-input-fg));
        --sl-input-focus-ring-color: var(--gl-focus-color);
    }
`;

export default css`
    ${colorsStyles}
    ${typography}
    ${spacing}
    ${animation}
    ${radius}
    ${globalColors}
    ${inputs}
    ${buttons}
    ${shell}
    ${message}
    ${shoelaceOverrides}
`;
