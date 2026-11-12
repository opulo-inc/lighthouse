/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --color-x-fg: var(--color-red-700);
        --color-x-fg-hover: var(--color-red-800);
        --color-y-fg: var(--color-green-700);
        --color-y-fg-hover: var(--color-green-800);
        --color-xy-fg: var(--color-amber-700);
        --color-xy-fg-hover: var(--color-amber-800);
        --color-z-fg: var(--color-blue-700);
        --color-z-fg-hover: var(--color-blue-800);
        --color-r-fg: var(--color-cyan-700);
        --color-r-fg-hover: var(--color-cyan-800);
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

    gl-button {
        &[data-x][data-y] {
            --quiet-fg: var(--color-xy-fg);
            --quiet-hover-fg: var(--color-xy-fg-hover);
            &[data-y="0"] {
                --quiet-fg: var(--color-x-fg);
                --quiet-hover-fg: var(--color-x-fg);
            }
            &[data-x="0"] {
                --quiet-fg: var(--color-y-fg);
                --quiet-hover-fg: var(--color-y-fg-hover);
            }
        }
        &[data-z] {
            --quiet-fg: var(--color-z-fg);
            --quiet-hover-fg: var(--color-z-fg-hover);
        }
        &[data-r] {
            --quiet-fg: var(--color-r-fg);
            --quiet-hover-fg: var(--color-r-fg-hover);
        }
    }

    .inputs {
        width: 100%;

        gl-field {
            width: 100%;

            &::part(caption) {
                text-align: right;
            }

            &[label="X"] {
                --label-fg: var(--color-x-fg);
                --prefix-fg: var(--color-x-fg);
            }
            &[label="Y"] {
                --label-fg: var(--color-y-fg);
                --prefix-fg: var(--color-y-fg);
            }
            &[label="Z"] {
                --label-fg: var(--color-z-fg);
                --prefix-fg: var(--color-z-fg);
            }
            &[label="R"] {
                --label-fg: var(--color-r-fg);
                --prefix-fg: var(--color-r-fg);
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

    .step-unit {
        width: 4ch;
    }
`;
