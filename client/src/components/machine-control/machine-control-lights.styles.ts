/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-panel {
        min-width: var(--size-container-4);
    }

    .light-control {
        & .inputs {
            display: flex;
            gap: 1em;
            align-items: center;

            & gl-menu {
                gap: 5px;
                height: var(--input-height);
                padding: var(--spacing-3) var(--spacing-1);
                background: transparent;

                & gl-menu-item {
                    aspect-ratio: 1 / 1;
                    min-width: unset;
                    padding: 5px;
                    border-radius: 50%;

                    background-color: var(--color, black);

                    &[selected] {
                        outline: 2px solid var(--color-primary-500);
                        outline-offset: 1px;
                    }
                }
            }
        }
    }
`;
