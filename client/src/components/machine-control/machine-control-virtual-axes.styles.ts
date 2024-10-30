/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    gl-panel {
        min-width: 380px;
    }

    h2 {
        all: unset;
        font: inherit;
        font-weight: bold;
    }

    .inputs {
        & gl-text-field {
            width: 13ch;
            text-align: right;
        }
    }
`;
