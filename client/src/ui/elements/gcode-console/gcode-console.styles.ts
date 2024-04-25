/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "base/lit";

export default css`
    :host {
        display: block;
        width: 100%;
        height: 100%;
    }

    form {
        height: 100%;
        display: grid;
        grid-template-columns: 4fr 1fr;
        grid-template-rows: auto min-content;
    }

    gl-console-output {
        grid-area: span 1 / span 2;
    }
`;
