/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        padding: var(--spacing-3);
    }

    :host > gl-stack > * {
        width: min(var(--size-container-4), 100%);
    }
`;
