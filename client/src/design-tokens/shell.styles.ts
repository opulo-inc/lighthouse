/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host,
    :root {
        /* <gl-shell>, <gl-activity-bar>, <gl-title-bar>, <gl-status-bar> & friends */

        --gl-title-bar-height: 2.5rem;
        --gl-title-bar-title-fg: var(--color-violet-600);
        --gl-status-bar-height: 2rem;
        --gl-shell-bg: var(--color-zinc-100);
        --gl-shell-main-bg: var(--color-zinc-50);
        --gl-activity-bar-item-size: 3.25rem;
        --gl-status-bar-bg: var(--color-zinc-100);
    }
`;
