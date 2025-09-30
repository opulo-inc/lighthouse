/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: grab;
        --focus-color: var(--focus-color);
        --focus-outline: 1px solid var(--focus-color);
        --outline-offset: -1px;
        --duration: var(--duration-s);

        --track-size: calc(var(--input-height) * 0.1);
        --handle-size: calc(var(--input-height) * 0.75);
        --handle-size-half: calc(var(--handle-size) * 0.5);
        --handle-size-neg-half: calc(var(--handle-size) * -0.5);
        --handle-border-size: calc(var(--input-height) * 0.1);
        --tick-width: calc(var(--input-height) * 0.1);
        --tick-height: calc(var(--input-height) * 0.35);

        --track-bg: var(--color-secondary-300);
        --track-fg: var(--color-primary-500);
        --handle-fg: var(--color-white);
        --handle-bg: var(--color-black);

        --disabled-track-bg: var(--color-gray-200);
        --disabled-track-fg: var(--color-gray-300);
        --disabled-handle-fg: var(--color-gray-300);
        --disabled-handle-bg: var(--color-black);

        display: flex;
        flex: 1;
        flex-direction: column;
        gap: var(--input-internal-spacing);

        outline: none;
    }

    [part="control"] {
        cursor: var(--cursor);

        isolation: isolate;

        display: grid;
        grid-template: 1fr / auto;
        align-items: center;

        height: var(--input-height);
    }

    [part="track"],
    [part="track-fill"] {
        z-index: 1;

        grid-area: 1 / 1 / 1 / 1;

        width: 100%;
        height: var(--track-size);
        border-radius: var(--radius-pill);

        background: var(--track-bg);
    }

    [part="track-fill"] {
        z-index: 2;
        width: calc(var(--fill-end-offset, 0) - var(--fill-start-offset, 0));
        margin-left: var(--fill-start-offset, 0);
        background: var(--track-fg);
    }

    [part="ticks"] {
        z-index: 0;

        display: flex;
        grid-area: 1 / 1 / 1 / 1;
        justify-content: space-between;

        margin-inline: var(--handle-size-half);

        & div {
            position: relative;
        }

        & div::after {
            content: "";

            position: absolute;

            display: block;

            width: var(--tick-width);
            height: var(--tick-height);
            margin-top: calc(var(--tick-height) * -0.5);
            margin-left: calc(var(--tick-width) * -0.5);
            border-radius: var(--radius-pill);

            background: var(--track-bg);
        }
    }

    [part="handle-positioning"] {
        position: relative;
        z-index: 3;

        display: flex;
        grid-area: 1 / 1 / 1 / 1;
        align-items: center;

        margin-inline: var(--handle-size-half);
    }

    [part="handle"] {
        position: absolute;
        z-index: 3;
        left: var(--handle-offset, 0%);

        aspect-ratio: 1/1;
        height: var(--handle-size);
        margin-left: var(--handle-size-neg-half);
        border: var(--handle-border-size) solid var(--handle-bg);
        border-radius: 50%;

        background: var(--handle-fg);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);
    }
    /*
        States
    */
    .dragging {
        cursor: grabbing;
    }
    :host([disabled]) {
        --track-bg: var(--disabled-track-bg);
        --track-fg: var(--disabled-track-fg);
        --handle-fg: var(--disabled-handle-fg);
        --handle-bg: var(--disabled-handle-bg);
    }
    :host([readonly]) {
        --cursor: initial;
    }
    :host(:focus-within) {
        --outline: var(--focus-outline);
    }

    /*
        Variants
    */
    :host([no-fill]) [part="track-fill"] {
        display: none;
    }
`;
