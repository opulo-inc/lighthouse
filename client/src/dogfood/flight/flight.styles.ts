/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        height: 100%;
    }

    gl-field[control-layout="switch"] {
        --spacing: var(--spacing-3);
        &::part(label-text) {
            font-weight: normal;
        }
    }
    gl-button[name="resume"],
    gl-button[name="pause"] {
        width: 12ch;
    }

    [part="header"] {
        min-height: var(--size-container-2);

        df-camera-preview {
            width: var(--size-container-3);
        }

        gl-panel {
            width: var(--size-container-2);

            p {
                margin: 0;
            }
        }
    }
`;
