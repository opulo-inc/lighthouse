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
        overflow: hidden;
        display: grid;

        width: 100%;
        height: 100%;
        max-height: 100%;
    }

    :host([layout="step"]) {
        max-width: var(--size-container-5);
        margin-inline: auto;
    }

    gl-tab-group {
        overflow: hidden;
        display: flex;
        flex-direction: column;

        width: 100%;
        height: 100%;

        > form {
            overflow: auto;
            flex: 1;

            > gl-tab-panel {
                > gl-stack {
                    max-width: var(--size-container-5);
                    margin: 0 auto;
                }
            }
        }
    }
`;
