/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    sl-card {
        width: 100%;
    }

    .light-control {
        & .inputs {
            display: flex;
            gap: 1em;
            align-items: center;

            & sl-range {
                flex: 1;
            }

            & sl-color-picker {
                line-height: 0;
                /* Fixes the preview being an oval */
                &::part(preview) {
                    box-sizing: border-box;
                }
            }
        }
    }
`;
