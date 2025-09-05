/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        max-width: var(--size-container-3);
    }

    gl-panel {
        width: 100%;
    }

    .xy-jog {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: var(--spacing-2);
    }

    gl-button[data-axis="x"] {
        --quiet-fg: var(--color-red-700);
        --quiet-hover-fg: var(--color-red-800);
    }
    gl-button[data-axis="y"] {
        --quiet-fg: var(--color-green-700);
        --quiet-hover-fg: var(--color-green-800);
    }
    gl-button[data-axis="xy"] {
        --quiet-fg: var(--color-amber-700);
        --quiet-hover-fg: var(--color-amber-800);
    }
    gl-button[data-axis="z"] {
        --quiet-fg: var(--color-blue-700);
        --quiet-hover-fg: var(--color-blue-800);
    }

    .inputs {
        width: 100%;

        gl-field {
            width: 100%;

            &::part(caption) {
                text-align: right;
            }

            &[label="X"] {
                --label-fg: var(--color-red-700);
                --prefix-fg: var(--color-red-800);
            }
            &[label="Y"] {
                --label-fg: var(--color-green-700);
                --prefix-fg: var(--color-green-800);
            }
            &[label="Z"] {
                --label-fg: var(--color-blue-700);
                --prefix-fg: var(--color-blue-800);
            }

            gl-text-input {
                text-align: right;

                &::part(prefix) {
                    font-size: 90%;
                    color: var(--prefix-fg);
                }
            }
        }
    }

    .step {
        gl-menu {
            width: 100%;

            gl-menu-item {
                --bg-selected: var(--color-violet-400);
                width: 100%;
            }
        }
    }
`;
