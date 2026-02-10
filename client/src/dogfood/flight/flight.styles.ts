/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        overflow: hidden;
        width: 100%;
        height: 100%;
    }

    gl-button {
        min-width: 12ch;
    }

    [part="progress-bar"] {
        &::part(handle) {
            display: none;
        }
    }

    [part="status-badges"] {
        gl-badge {
            gap: 0.25em;
            align-items: center;
            width: 100%;
            height: 2.5em;
        }
    }

    [part="monitor-controls"] {
        width: 100%;

        gl-stack {
            flex-grow: 1;
        }

        gl-button {
            width: 100%;
            &::part(base) {
                justify-content: flex-start;
            }
        }
    }
`;
