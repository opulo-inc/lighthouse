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

    df-cameras {
        width: 100%;
        aspect-ratio: 16 / 9;
    }

    gl-field {
        max-width: 100%;

        &:has(gl-field) {
            &::part(control) {
                display: flex;
                flex-direction: column;
                align-items: stretch;
                gap: var(--spacing-2);
            }
        }

        > gl-field {
            &::part(label-text) {
                min-width: 5ch;
            }
        }

        gl-text-input {
            max-width: 100%;
            &::part(input-container) {
                flex: 1;
            }
            &::part(suffix) {
                flex: 0 1 max-content;
            }

            &.error {
                --fg: var(--color-danger-600);
            }
        }

        label {
            &.x {
                color: var(--color-x-fg);
            }
            &.y {
                color: var(--color-y-fg);
            }
            &.z {
                color: var(--color-z-fg);
            }
            &.r {
                color: var(--color-r-fg);
            }
        }

        &.is-color {
            label {
                &.r {
                    color: var(--color-red-700);
                }
                &.g {
                    color: var(--color-green-700);
                }
                &.b {
                    color: var(--color-blue-700);
                }
                &.w {
                    color: var(--color-white-700);
                }
            }
        }
    }
`;
