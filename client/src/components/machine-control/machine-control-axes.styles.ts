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

    .xy-jog {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: var(--gl-spacing-2);
    }

    .inputs {
        width: 100%;
        & gl-text-field {
            text-align: right;
        }
    }
`;
