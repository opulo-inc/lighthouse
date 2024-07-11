/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        user-select: none;

        display: flex;
        flex-direction: row;
        gap: var(--gl-spacing-2);
        align-items: center;

        height: 100%;
        padding: var(--gl-spacing-2) var(--gl-spacing-3);

        background: transparent;
        border-radius: var(--gl-radius-s);

        transition: var(--gl-duration-s) background;
    }

    :host(:last-of-type) {
        border-right: none;
    }

    [part="icon"] {
        color: var(--color-secondary-600);
    }

    [part="label"] {
        overflow: hidden;
        flex-shrink: 0;

        max-width: 12ch;

        text-overflow: ellipsis;
        white-space: nowrap;
    }

    [part="buttons"] {
        display: flex;
        flex-direction: row;
        margin-left: var(--gl-spacing-2);
    }

    .icon-stack {
        display: grid;
        grid-template: 1fr / 1fr;
        place-items: center;
    }

    .icon-stack > * {
        grid-area: 1/1/1/1;
        transition: var(--gl-duration-s) opacity;
    }

    .close-icon,
    .modified-icon {
        opacity: 0;
    }

    gl-button {
        --padding: 0;
        --border: none;
        --base-fg: var(--color-secondary-800);

        font-size: 80%;
        line-height: 0;
    }

    :host([modified]) {
        & .modified-icon {
            opacity: 1;
        }
    }

    :host([selected]) {
        background-color: var(--color-secondary-300);
    }

    :host(:hover) {
        background-color: var(--color-secondary-400);
    }

    :host([selected]),
    :host(:hover) {
        & .close-icon {
            opacity: 1;
        }

        & gl-button:hover {
            & .modified-icon {
                opacity: 0;
            }
        }

        & [part="icon"] {
            color: var(--color-secondary-800);
        }
    }
`;
