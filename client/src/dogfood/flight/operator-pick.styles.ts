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

    [part="details"] {
        width: var(--size-container-3);

        gl-panel {
            width: 100%;
        }
    }

    [part="controls"] {
        width: var(--size-container-2);
    }

    [part="actions"] {
        width: var(--size-container-2);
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
