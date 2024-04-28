/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        font-size: var(--sl-font-size-small);
    }

    gl-list.object gl-list-item {
        display: grid;
        gap: var(--sl-spacing-small);
        grid-template-columns: minmax(15ch, max-content) 1fr;
        align-items: baseline;
    }

    gl-list-item span {
        display: block;
        &.key {
            font-weight: bold;
            text-overflow: ellipsis;
            overflow: hidden;
        }
    }
`;
