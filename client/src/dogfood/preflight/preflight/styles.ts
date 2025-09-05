/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        height: 100%;
        overflow: hidden;
        max-height: 100%;
    }

    main {
        width: 100%;
        height: 100%;
        min-width: var(--size-container-5);
        display: grid;
        place-items: center;
        padding: 0;

        ::slotted(*) {
            width: 100%;
            height: 100%;
        }
    }
`;
