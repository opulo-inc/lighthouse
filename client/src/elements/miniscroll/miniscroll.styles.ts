/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --scroll-shadow-strength: 0.4;
        --_scroll-shadow-color: rgba(0 0 0 / var(--scroll-shadow-strength));
        --_scroll-shadow-transform-first: none;
        --_scroll-shadow-transform-last: none;
        --_scroll-shadow-display: none;

        display: flex;
        gap: 1px;
        align-items: center;
    }

    .scrollable-area {
        flex: 1;
    }

    .scroll-button {
        --outline-offset: -1px;
        --gl-button-radius: 0;
        --base-fg: var(--color-secondary-900);
        --disabled-fg: var(--color-secondary-500);

        position: relative;

        /* Scroll shadows */
        &::after {
            pointer-events: none;
            content: "";

            position: absolute;
            z-index: 1;
            inset: -1px;

            display: var(--_scroll-shadow-display);

            opacity: 1;
            background: linear-gradient(to var(--_scroll-shadow-direction), var(--_scroll-shadow-color), #0000);
            mix-blend-mode: multiply;

            transition: opacity var(--gl-duration-m);
        }
        &:first-of-type::after {
            --_scroll-shadow-direction: var(--_scroll-shadow-direction-first);

            transform: var(--_scroll-shadow-transform-first);
        }
        &:last-of-type::after {
            --_scroll-shadow-direction: var(--_scroll-shadow-direction-last);

            transform: var(--_scroll-shadow-transform-last);
        }

        &[disabled]::after {
            opacity: 0;
        }
    }

    /* Vertical */

    :host(:not([horizontal])) {
        --_scroll-shadow-direction-first: bottom;
        --_scroll-shadow-direction-last: top;
        --_scroll-shadow-transform-first: translateY(1lh);
        --_scroll-shadow-transform-last: translateY(-1lh);

        flex-direction: column;
        height: 100%;
    }

    :host(:not([horizontal])) .scrollable-area {
        overflow-y: hidden;
    }

    :host(:not([horizontal])) .scroll-button {
        width: 100%;
        height: 1lh;
    }

    :host(:not([horizontal])) .scroll-button::part(base) {
        width: 100%;
    }

    /* Horizontal */

    :host([horizontal]) {
        --_scroll-shadow-direction-first: right;
        --_scroll-shadow-direction-last: left;
        --_scroll-shadow-transform-first: translateX(2ch);
        --_scroll-shadow-transform-last: translateX(-2ch);

        flex-direction: row;
        align-items: stretch;
        width: 100%;
    }

    :host([horizontal]) .scrollable-area {
        overflow-x: hidden;
    }

    :host([horizontal]) .scroll-button {
        --padding: 0;
        --height: auto;

        width: 2ch;
    }

    :host([horizontal]) .scroll-button::part(base) {
        width: 100%;
    }

    /* Shadows */

    :host([shadow]) {
        --_scroll-shadow-display: block;
    }
`;
