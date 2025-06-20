/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
    }

    .base {
        display: grid;

        > * {
            grid-area: 1 / 1;
        }

        .image-container {
            display: grid;

            > * {
                grid-area: 1 / 1;
            }

            gl-settings-workbench-camera-preview {
                z-index: 1;
                width: 100%;
                aspect-ratio: 16 / 9;
            }

            canvas {
                z-index: 2;
                width: 100%;
                height: 100%;
                object-fit: cover;
                aspect-ratio: 16 / 9;
            }
        }

        gl-button-group {
            z-index: 3;
            width: 100%;

            gl-button[name="camera"] {
                --fg: var(--color-cyan-600);
                --focus-color: var(--fg);

                &[checked] {
                    --fg: var(--color-pink-600);
                }
            }
        }
    }
`;
