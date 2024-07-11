/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: grab;
        --focus-color: var(--gl-focus-color);
        --focus-outline: 1px solid var(--focus-color);
        --outline-offset: -1px;
        --duration: var(--gl-duration-s);

        --track-size: calc(var(--gl-input-height) * 0.1);
        --handle-size: calc(var(--gl-input-height) * 0.75);
        --handle-size-half: calc(var(--handle-size) * 0.5);
        --handle-size-neg-half: calc(var(--handle-size) * -0.5);
        --handle-border-size: calc(var(--gl-input-height) * 0.1);
        --tick-width: calc(var(--gl-input-height) * 0.1);
        --tick-height: calc(var(--gl-input-height) * 0.35);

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
        gap: var(--gl-input-internal-spacing);

        outline: none;
    }

    [part="label"] {
        display: flex;
    }

    [part="label-suffix"] {
        margin-inline-start: auto;
    }

    [part="control"] {
        cursor: var(--cursor);

        isolation: isolate;

        display: grid;
        grid-template: 1fr / auto;
        align-items: center;

        height: var(--gl-input-height);

        color: var(--fg);
    }

    [part="track"],
    [part="track-fill"] {
        z-index: 1;

        grid-area: 1 / 1 / 1 / 1;

        width: 100%;
        height: var(--track-size);

        background: var(--track-bg);
        border-radius: var(--gl-radius-pill);
    }

    [part="track-fill"] {
        z-index: 2;
        width: calc(var(--fill-end-offset) - var(--fill-start-offset));
        margin-left: var(--fill-start-offset);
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

            background: var(--track-bg);
            border-radius: var(--gl-radius-pill);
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

        background: var(--handle-fg);
        border: var(--handle-border-size) solid var(--handle-bg);
        border-radius: 50%;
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
