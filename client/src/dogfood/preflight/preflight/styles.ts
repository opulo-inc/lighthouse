/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        overflow: hidden;
        height: 100%;
        max-height: 100%;
    }

    main {
        display: grid;
        place-items: center;

        width: 100%;
        min-width: var(--size-container-5);
        height: 100%;
        padding: 0;

        ::slotted(*) {
            width: 100%;
            height: 100%;
        }
    }
`;
