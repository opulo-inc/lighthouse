/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        padding: var(--gl-spacing-3);
    }

    :host > gl-stack > * {
        width: min(650px, 100%);
    }
`;
