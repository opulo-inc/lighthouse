/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        height: 100%;
        width: 100%;
    }
    .container {
        height: 100%;
        width: 100%;
    }

    gl-panel {
        width: var(--size-container-4);
    }

    gl-message {
        width: 100%;
    }
`;
