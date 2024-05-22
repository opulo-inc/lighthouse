/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        font-size: var(--gl-font-size-s);
    }

    gl-list.object gl-list-item {
        display: grid;
        grid-template-columns: minmax(15ch, max-content) 1fr;
        gap: var(--gl-spacing-5);
        align-items: baseline;
    }

    gl-list-item span {
        display: block;
        &.key {
            overflow: hidden;
            font-weight: bold;
            text-overflow: ellipsis;
        }
    }
`;
