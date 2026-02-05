/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        height: 100%;
        width: 100%;
        overflow: hidden;
    }

    gl-host-error::part(message) {
        width: 100%;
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
