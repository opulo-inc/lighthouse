/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/base/lit";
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

const semanticColorMap = {
    primary: "violet",
    accent: "sky",
    secondary: "gray",
    negative: "rose",
};

const semanticColorRules = Object.entries(semanticColorMap)
    .map(([k, v]) => {
        return `
        --gl-color-${k}: var(--color-${v}-500);
        --color-${k}-50: var(--color-${v}-50);
        --color-${k}-100: var(--color-${v}-100);
        --color-${k}-200: var(--color-${v}-200);
        --color-${k}-300: var(--color-${v}-300);
        --color-${k}-400: var(--color-${v}-400);
        --color-${k}-500: var(--color-${v}-500);
        --color-${k}-600: var(--color-${v}-600);
        --color-${k}-700: var(--color-${v}-700);
        --color-${k}-800: var(--color-${v}-800);
        --color-${k}-900: var(--color-${v}-900);
        --color-${k}-950: var(--color-${v}-950);
    `;
    })
    .join("\n");

const semanticColors = css`
    :host,
    :root {
        ${unsafeCSS(semanticColorRules)};
    }
`;

const shoelaceOverrides = css`
    :host,
    :root {
        --sl-panel-background-color: black;
    }
`;

export default css`
    ${colorsStyles}
    ${typography}
    ${spacing}
    ${animation}
    ${radius}
    ${semanticColors}
    ${shoelaceOverrides}

    :host,
    :root {
        /*
        Global colors
        */
        --gl-bg: var(--color-black);
        --gl-fg: var(--color-white);
        --gl-accent-color: var(--color-cyan-600);
        --gl-focus-color: var(--color-cyan-600);
        --gl-error-color: var(--color-rose-500);
        --gl-disabled-fg: var(--color-gray-700);
        --gl-disabled-bg: var(--color-not-black);

        /*
        <gl-text-input> & friends
        */
        --gl-input-fg: var(--gl-fg);
        --gl-input-bg: var(--color-not-black);
        --gl-input-placeholder-fg: orange;
        --gl-input-disabled-fg: var(--gl-disabled-fg);
        --gl-input-disabled-bg: var(--gl-disabled-bg);
        --gl-input-error-msg-fg: white;
        --gl-input-error-msg-bg: var(--gl-error-color);

        --gl-input-height: 2.25rem;
        --gl-input-padding: var(--gl-spacing-2) var(--gl-spacing-2);
        --gl-input-internal-spacing: var(--gl-spacing-3);

        /*
        <gl-button> & friends
        */
        --gl-button-padding: var(--gl-spacing-2) var(--gl-spacing-4);
        --gl-button-internal-spacing: var(--gl-input-internal-spacing);
        --gl-button-icon-size: 120%;

        --gl-button-fg: var(--gl-fg);
        --gl-button-bg: var(--color-violet-300);
        --gl-button-hover-fg: var(--color-violet-200);
        --gl-button-quiet-fg: var(--color-violet-700);
        --gl-button-quiet-hover-fg: var(--color-violet-600);

        --gl-button-disabled-fg: var(--gl-disabled-fg);
        --gl-button-disabled-bg: var(--gl-disabled-bg);
        --gl-button-disabled-quiet-fg: var(--color-gray-400);

        --gl-button-accent-fg: var(--gl-fg);
        --gl-button-accent-bg: var(--color-sky-300);
        --gl-button-accent-hover-fg: var(--color-sky-200);
        --gl-button-accent-quiet-fg: var(--color-sky-700);
        --gl-button-accent-quiet-hover-fg: var(--color-sky-600);

        --gl-button-secondary-fg: var(--gl-fg);
        --gl-button-secondary-bg: var(--color-gray-300);
        --gl-button-secondary-hover-fg: var(--color-gray-200);
        --gl-button-secondary-quiet-fg: var(--color-gray-700);
        --gl-button-secondary-quiet-hover-fg: var(--color-gray-600);

        --gl-button-negative-fg: var(--gl-fg);
        --gl-button-negative-bg: var(--color-rose-300);
        --gl-button-negative-hover-fg: var(--color-rose-200);
        --gl-button-negative-quiet-fg: var(--color-rose-700);
        --gl-button-negative-quiet-hover-fg: var(--color-rose-600);

        --gl-button-action-padding: var(--gl-spacing-2);
        --gl-button-action-icon-size: 120%;

        --gl-button-toggle-padding: var(--gl-spacing-2);
        --gl-button-toggle-icon-size: 120%;
        --gl-button-toggle-fg: var(--color-gray-700);
        --gl-button-toggle-bg: transparent;
        --gl-button-toggle-hover-fg: var(--color-gray-900);
        --gl-button-toggle-active-fg: var(--color-white);
        --gl-button-toggle-active-bg: var(--color-sky-300);
    }
`;
