/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-panel {
        min-width: 480px;
    }

    .light-control {
        & .inputs {
            display: flex;
            gap: 1em;
            align-items: center;

            & gl-menu {
                height: var(--gl-input-height);
                background: transparent;
                padding: var(--gl-spacing-3) var(--gl-spacing-1);
                gap: 5px;

                & gl-menu-item {
                    min-width: unset;
                    aspect-ratio: 1 / 1;
                    background-color: var(--color);
                    border-radius: 50%;
                    padding: 5px;

                    &[selected] {
                        outline: 2px solid var(--color-primary-500);
                        outline-offset: 1px;
                    }
                }
            }
        }
    }
`;
