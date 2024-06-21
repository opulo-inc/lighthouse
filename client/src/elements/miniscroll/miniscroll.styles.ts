/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        gap: 1px;
        align-items: center;

        --scroll-shadow-strength: 0.4;
        --_scroll-shadow-color: rgba(0 0 0 / var(--scroll-shadow-strength));
        --_scroll-shadow-transform-first: none;
        --_scroll-shadow-transform-last: none;
        --_scroll-shadow-display: none;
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
            position: absolute;
            inset: -1px;
            z-index: 1;
            display: var(--_scroll-shadow-display);
            pointer-events: none;
            content: "";
            background: linear-gradient(to var(--_scroll-shadow-direction), var(--_scroll-shadow-color), #0000);
            mix-blend-mode: multiply;
            opacity: 1;
            transition: opacity var(--gl-duration-m);
        }
        &:first-of-type::after {
            transform: var(--_scroll-shadow-transform-first);
            --_scroll-shadow-direction: var(--_scroll-shadow-direction-first);
        }
        &:last-of-type::after {
            transform: var(--_scroll-shadow-transform-last);
            --_scroll-shadow-direction: var(--_scroll-shadow-direction-last);
        }

        &[disabled]::after {
            opacity: 0;
        }
    }

    /* Vertical */

    :host(:not([horizontal])) {
        flex-direction: column;
        height: 100%;

        --_scroll-shadow-direction-first: bottom;
        --_scroll-shadow-direction-last: top;
        --_scroll-shadow-transform-first: translateY(1lh);
        --_scroll-shadow-transform-last: translateY(-1lh);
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
        flex-direction: row;
        align-items: stretch;
        width: 100%;

        --_scroll-shadow-direction-first: right;
        --_scroll-shadow-direction-last: left;
        --_scroll-shadow-transform-first: translateX(2ch);
        --_scroll-shadow-transform-last: translateX(-2ch);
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
