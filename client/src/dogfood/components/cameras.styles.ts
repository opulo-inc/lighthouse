/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        contain: paint layout;
        overflow: hidden;
        display: block;

        width: 100%;
        height: 100%;
        padding: var(--spacing-3);

        background: #000;
    }

    [part="base"] {
        display: grid;
        grid-template: 1fr / 1fr;
        width: 100%;
        height: 100%;
        background: var(--color-zinc-100);

        > * {
            grid-area: 1 / 1;
        }

        [part="vision-image"] {
            width: 100%;
            height: 100%;
            object-fit: cover;
        }

        [part="crosshair-overlay"] {
            pointer-events: all;

            z-index: 3;

            width: 100%;
            height: 100%;

            object-fit: cover;
        }

        [part="message-overlay"] {
            /* background: var(--color-green-500);
            opacity: 0.75; */
            pointer-events: none;
            z-index: 4;
            width: 100%;
            height: fit-content;

            ::slotted(*) {
                pointer-events: auto;
            }
        }

        [part="controls-overlay"] {
            pointer-events: none;

            z-index: 5;

            align-self: flex-end;

            width: 100%;
            height: fit-content;

            gl-button-group {
                pointer-events: auto;
                align-items: center;
            }
            gl-menu {
                pointer-events: auto;
            }
        }
    }
`;
