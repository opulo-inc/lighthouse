/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

/**
 * Helper styles for shoelace form controls.
 */
export default css`
    /* An input with its label on the left side instead of above */
    sl-input.horizontal {
        &::part(form-control) {
            display: grid;
            grid-template-columns: minmax(min-content, max-content) 1fr;
            gap: var(--sl-spacing-3x-small) 1rem;
            align-items: center;
        }
        &::part(input) {
            width: 100%;
        }

        span {
            user-select: none;
        }
    }

    sl-input.align-text-right {
        &::part(input) {
            text-align: right;
        }
    }

    /* Icon-only button */
    sl-button:has(gl-icon:only-child) {
        width: var(--sl-input-height-medium);
        aspect-ratio: 1/1;

        &::part(base) {
            display: inline-grid;
            place-items: center;
            line-height: 0;
        }
        &::part(label) {
            padding: 0;
            box-sizing: border-box;
        }

        & gl-icon {
            display: block;
            font-size: 1.5em;
        }
    }

    /* Button with text and an icon */
    sl-button:has(gl-icon:not(:only-child)) {
        &::part(base) {
            display: flex;
            place-items: center;
            line-height: 0;
        }

        &::part(label) {
            display: inline-flex;
            place-items: center;
            gap: 0.5ch;
        }

        & gl-icon {
            font-size: 1.25em;
        }
    }

    /* sl-button's prefix/suffix slots *really* don't work well with gl-icon or
    inside our layout helpers due to their usage of content-box. If we
    accidentally use a slot, make the element really ugly */
    sl-button:has(gl-icon[slot]) {
        outline: 5px solid red;
        outline-offset: 5px;
        &::part(base) {
            background-color: magenta;
        }
    }

    sl-button-group {
        &::part(base) {
            /* This nonsense fixes the fact that sl-buttons actually overlap in
            button groups, again, due to the use of content-box */
            gap: calc(var(--sl-input-border-width) * 2);
        }
    }

    /* A text input with a button next to it */
    .input-with-button {
        display: flex;
        align-items: flex-end;
        --gap: var(--sl-spacing-small);
        gap: var(--gap);

        & sl-input {
            flex: 1;
        }

        &.gapless {
            --gap: 0;

            & sl-input::part(base) {
                border-top-right-radius: 0;
                border-bottom-right-radius: 0;
            }
            & sl-button::part(base) {
                border-top-left-radius: 0;
                border-bottom-left-radius: 0;
            }
        }
    }

    /* An input with an icon button slotted inside */
    sl-input:has(sl-button[slot]) {
        & sl-button[slot] {
            margin-inline-end: 0;
            --normal-color: var(--sl-color-primary-600);
            --active-color: var(--sl-color-primary-500);
            --hover-color: var(--sl-color-primary-700);
            --color: var(--normal-color);

            &:not(:last-of-type) {
                margin-right: -0.75em;
            }

            &::part(base) {
                color: var(--color);
                border: transparent;
                background: transparent;
            }

            &:hover:not(disabled) {
                --color: var(--hover-color);
            }
            &:active:not(disabled) {
                --color: var(--active-color);
            }

            &[variant="success"] {
                --normal-color: var(--sl-color-success-600);
                --active-color: var(--sl-color-success-500);
                --hover-color: var(--sl-color-success-700);
            }
            &[variant="warning"] {
                --normal-color: var(--sl-color-warning-600);
                --active-color: var(--sl-color-warning-500);
                --hover-color: var(--sl-color-warning-700);
            }
            &[variant="danger"] {
                --normal-color: var(--sl-color-danger-600);
                --active-color: var(--sl-color-danger-500);
                --hover-color: var(--sl-color-danger-700);
            }
        }
    }

    /* An input with an icon (not a button) slotted */
    sl-input:has(gl-icon[slot]) {
        & gl-icon[slot="suffix"] {
            margin-inline-end: 0.75em;
        }
        & gl-icon[slot="prefix"] {
            margin-inline-start: 0.75em;
        }
    }

    /* Switch controls */
    sl-switch {
        --height: var(--sl-toggle-size-large);
        --thumb-size: var(--height);

        &::part(base) {
            display: flex;
            flex-direction: row-reverse;
            justify-content: space-between;
        }

        &::part(label) {
            font-size: var(--sl-input-label-font-size-medium);
            line-height: inherit;
            margin-inline: 0;
        }
    }

    /* Color picker */
    sl-color-picker {
        &::part(trigger) {
            box-sizing: border-box;
        }
    }
`;
