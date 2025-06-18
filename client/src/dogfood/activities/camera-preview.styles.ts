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

    gl-button-group {
        width: 100%;

        gl-button {
            --fg: var(--color-cyan-600);
            --focus-color: var(--fg);

            &[checked] {
                --fg: var(--color-pink-600);
            }
        }
    }
    div {
        display: grid;

        > * {
            grid-area: 1 / 1;
        }

        gl-settings-workbench-camera-preview {
            width: 100%;
            aspect-ratio: 16 / 9;
        }

        gl-button-group {
            z-index: 1;
        }
    }
`;
