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

    gl-host-error::part(message) {
        width: 100%;
    }

    gl-panel {
        width: 100%;
    }

    [part="controls"] {
        padding: var(--size-16);
        gl-panel {
            width: var(--size-container-2);
        }
    }

    [part="actions"] {
        &::part(actions) {
            gap: var(--spacing-3);
        }
    }

    .long-buttons {
        gl-button {
            width: 100%;
            &::part(base) {
                justify-content: flex-start;
            }
        }
    }
`;
