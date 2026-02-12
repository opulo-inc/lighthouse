/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --max-width: unset;
        --max-height: unset;
        --backdrop-opacity: 0.1;
        --backdrop-color: rgb(46 16 101 / var(--backdrop-opacity));
        --animation-duration: var(--duration-s);
        --backdrop-animation-duration: var(--duration-xs);
        --viewport-padding: 16px;
        --_translate-start: translateY(-5%);
    }

    dialog {
        top: 0;
        left: 0;

        overflow: hidden;
        grid-template: 1fr / 1fr;
        place-content: center;

        width: 100%;
        max-width: 100lvw;
        height: 100%;
        max-height: 100lvh;
        margin: 0;
        padding: var(--viewport-padding);
        border: none;

        color: inherit;

        background-color: transparent;
        outline: none;
    }

    dialog[open] {
        display: grid;
    }

    [part="container"] {
        overflow: hidden;
        display: grid;
        grid-template: 1fr / 1fr;
        place-content: center;

        width: 100%;
        max-width: var(--max-width);
        height: auto;
        max-height: var(--max-height);
        margin: auto;
        border-radius: var(--radius-s);
    }

    [part="header"] {
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    gl-panel {
        --bg: var(--shell-main-bg);
        --divider: none;

        overflow: hidden;
        width: 100%;
        max-height: 100%;
    }

    /* Variants */

    :host([size="small"]) {
        --max-width: 320px;
        --max-height: 280px;
    }

    :host([size="medium"]) {
        --max-width: 480px;
        --max-height: 320px;
    }

    :host([size="large"]) {
        --max-width: 960px;
        --max-height: 600px;
        --_translate-start: scale(80%);
    }

    :host([full-height]) {
        --max-height: 100%;
    }

    :host([placement="right"]),
    :host([placement="left"]) {
        --max-width: 480px;
        --max-height: 100%;
        --viewport-padding: 0;

        & [part="container"] {
            height: 100%;
        }
    }
    :host([placement="right"]) {
        --_translate-start: translateX(10%);
    }
    :host([placement="left"]) {
        --_translate-start: translateX(-10%);
    }

    :host([placement="right"]) [part="container"] {
        margin-right: 0;
    }
    :host([placement="left"]) [part="container"] {
        margin-left: 0;
    }

    /* Animations */

    /* stylelint-disable no-duplicate-selectors */
    dialog {
        animation: dialog-out var(--animation-duration) ease-out;
    }

    dialog[open] {
        animation: dialog-in var(--animation-duration) ease-out;
        &::backdrop {
            animation: backdrop-in var(--backdrop-animation-duration) ease-out forwards;
        }
    }

    @keyframes dialog-in {
        from {
            transform: var(--_translate-start);
            display: none;
            opacity: 0;
        }
        to {
            transform: translateY(0) scale(1);
            display: grid;
            opacity: 1;
        }
    }

    @keyframes dialog-out {
        from {
            display: grid;
            opacity: 1;
        }

        to {
            display: none;
            opacity: 0;
        }
    }

    @keyframes backdrop-in {
        from {
            background-color: transparent;
            backdrop-filter: blur(0) saturate(100%);
        }

        to {
            background-color: var(--backdrop-color);
            backdrop-filter: blur(2px) saturate(120%);
        }
    }
`;
