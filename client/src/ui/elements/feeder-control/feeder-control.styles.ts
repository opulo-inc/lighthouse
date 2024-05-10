/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        padding: var(--sl-spacing-small);
    }

    :host > gl-stack > * {
        width: min(650px, 100%);
    }

    .feeders {
        display: grid;
        grid-template-columns: repeat(10, 1fr);

        & sl-button {
            &::part(base) {
                border-radius: 0;
                background: var(--sl-color-neutral-100);
                color: var(--sl-color-neutral-500);
            }

            &.present {
                &::part(base) {
                    background: var(--sl-color-neutral-50);
                    color: var(--sl-color-cyan-500);
                }
            }
            &.initialized {
                &::part(base) {
                    background: var(--sl-color-neutral-50);
                    color: var(--sl-color-green-700);
                    font-weight: bold;
                }
            }
        }
    }
`;
