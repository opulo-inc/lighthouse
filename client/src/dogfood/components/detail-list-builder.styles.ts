/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    .detail-list {
        --color-x-fg: var(--color-red-700);
        --color-y-fg: var(--color-green-700);
        --color-z-fg: var(--color-blue-700);
        --color-r-fg: var(--color-cyan-700);
        --label-width: 15ch;

        gl-field {
            &[horizontal] {
                &::part(label) {
                    width: var(--label-width);
                    text-align: right;
                }
            }

            gl-text-input {
                width: fit-content;
                &::part(input-container) {
                    flex: unset;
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
        }

        h2 {
            --header-fg: var(--color-primary-700);
            --border-width: 1px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: var(--size-2);

            width: 100%;
            border-bottom: var(--border-width) solid var(--header-fg);

            font-size: var(--font-size-m);
            font-weight: var(--font-weight-bold);
            color: var(--header-fg);
            text-align: left;

            &:first-child {
                margin-top: 0;
            }

            span:first-child {
                flex: 1;
            }

            gl-badge {
                margin-block: var(--size-2);
            }
        }
    }
`;
