/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --cursor: pointer;
        --switch-padding: var(--gl-input-padding);
        --switch-height: calc(var(--gl-input-height) * 0.75);
        --focus-color: var(--gl-focus-color);
        --focus-outline: 1px solid var(--focus-color);
        --outline-offset: 2px;
        --duration: var(--gl-duration-s);

        --off-border: var(--color-secondary-500);
        --off-bg: var(--color-black);
        --off-actuator: var(--color-secondary-500);
        --on-border: var(--color-primary-500);
        --on-bg: var(--color-primary-500);
        --on-actuator: var(--color-white);
        --disabled-border: var(--gl-input-disabled-fg);
        --disabled-bg: var(--color-black);
        --disabled-actuator: var(--gl-input-disabled-fg);

        --border: var(--off-border);
        --bg: var(--off-bg);
        --actuator: var(--off-actuator);

        display: flex;
        gap: var(--gl-input-internal-spacing);
        align-items: center;

        height: var(--gl-input-height);

        outline: none;
    }

    [part="label"] {
        display: flex;
    }

    [part="label-suffix"] {
        margin-inline-start: auto;
    }

    [part="spacer"] {
        flex: 1;
    }

    [part="control"] {
        cursor: var(--cursor);

        display: flex;
        align-items: center;

        aspect-ratio: 1.75/1;
        height: var(--switch-height);
        padding: var(--switch-padding);

        color: var(--fg);

        background: var(--bg);
        border: 2px solid var(--border);
        border-radius: var(--gl-radius-pill);
        outline: var(--outline, none);
        outline-offset: var(--outline-offset);

        transition:
            background var(--duration),
            border var(--duration);
    }

    [part="actuator"] {
        aspect-ratio: 1/1;
        height: 100%;
        background: var(--actuator);
        border-radius: 50%;
    }

    [part="actuator-spacer"] {
        flex: 0;
        transition: flex var(--duration);
    }
    :host([checked]) [part="actuator-spacer"] {
        flex: 1;
    }

    /*
        States
    */
    :host([checked]) {
        --border: var(--on-border);
        --bg: var(--on-bg);
        --actuator: var(--on-actuator);
    }
    :host([disabled]) {
        --border: var(--disabled-border);
        --bg: var(--disabled-bg);
        --actuator: var(--disabled-actuator);
    }

    :host(:focus-within) {
        --outline: var(--focus-outline);
    }
`;
