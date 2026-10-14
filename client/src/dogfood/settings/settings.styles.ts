/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --color-x-fg: var(--color-red-700);
        --color-y-fg: var(--color-green-700);
        --color-z-fg: var(--color-blue-700);
        --color-r-fg: var(--color-cyan-700);
    }

    :host([layout="workbench"]) {
        height: 100%;
        max-height: 100%;
        width: 100%;
        display: grid;
        overflow: hidden;
    }

    :host([layout="step"]) {
        max-width: var(--size-container-5);
        margin-inline: auto;
    }

    gl-tab-group {
        height: 100%;
        width: 100%;
        display: flex;
        flex-direction: column;
        overflow: hidden;

        > form {
            flex: 1;
            overflow: auto;

            > gl-tab-panel {
                > gl-stack {
                    max-width: var(--size-container-5);
                    margin: 0 auto;
                }
            }
        }
    }
`;
