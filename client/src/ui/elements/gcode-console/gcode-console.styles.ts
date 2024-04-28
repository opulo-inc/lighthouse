/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: block;
        width: 100%;
        height: 100%;
    }

    form {
        height: 100%;
        display: grid;
        grid-template-rows: auto min-content;
        --sl-input-border-radius-medium: 0;
    }

    sl-button {
        width: 15ch;
    }
`;
