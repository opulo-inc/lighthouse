/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: pointer;
        --switch-padding: var(--input-padding, 1px);
        --switch-height: calc(var(--input-height, 32px) * 0.75);
        --focus-color: var(--focus-color);
        --focus-outline: 1px solid var(--focus-color);
        --outline-offset: 2px;
        --duration: var(--duration-s, 0ms);

        --off-border: var(--color-secondary-500);
        --off-bg: var(--color-black, black);
        --off-knob: var(--color-secondary-600, white);
        --on-border: var(--color-primary-500);
        --on-bg: var(--color-primary-500, white);
        --on-knob: var(--input-fg, black);
        --disabled-border: var(--color-zinc-300);
        --disabled-bg: var(--color-zinc-100);
        --disabled-knob: var(--color-zinc-500);
        --readonly-bg: var(--color-zinc-200);
        --readonly-on: var(--color-primary-500);
        --readonly-off: var(--color-secondary-500);

        --border: var(--off-border);
        --bg: var(--off-bg);
        --knob: var(--off-knob);

        display: flex;
        gap: var(--input-internal-spacing, 0);
        align-items: center;

        height: var(--input-height, 32px);

        outline: none;
    }

    [part="control"] {
        cursor: var(--cursor);

        display: flex;
        align-items: center;

        aspect-ratio: 1.75/1;
        height: var(--switch-height);
        padding: var(--switch-padding);

        background: var(--bg);
        border: 2px solid var(--border);
        border-radius: var(--radius-pill);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);

        transition:
            background var(--duration),
            border var(--duration);
    }

    [part="knob"] {
        aspect-ratio: 1/1;
        height: 100%;
        background: var(--knob);
        border-radius: 50%;
    }

    [part="knob-spacer"] {
        flex: 0;
        transition: flex var(--duration);
    }
    :host([checked]) [part="knob-spacer"] {
        flex: 1;
    }

    [part="icon"] {
        display: none;
        font-weight: var(--font-weight-bold);
        color: var(--bg);
    }
    :host([checked]) [part="icon"] {
        display: block;
    }

    /*
        States
    */
    :host([checked]) {
        --border: var(--on-border);
        --bg: var(--on-bg);
        --knob: var(--on-knob);
    }
    :host([disabled]) {
        --border: var(--disabled-border);
        --bg: var(--disabled-bg);
        --knob: var(--disabled-knob);
        --cursor: revert;
    }
    :host([readonly]) {
        --border: var(--readonly-off);
        --bg: var(--readonly-bg);
        --knob: var(--readonly-off);
        --cursor: revert;
    }
    :host([readonly][checked]) {
        --border: var(--readonly-on);
        --bg: var(--readonly-bg);
        --knob: var(--readonly-on);
        --cursor: revert;
    }

    :host(:focus-within) {
        --outline: var(--focus-outline);
    }
`;
