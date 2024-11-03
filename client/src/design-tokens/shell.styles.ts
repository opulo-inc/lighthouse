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

        --title-bar-height: 2.5rem;
        --title-bar-title-fg: var(--color-violet-600);
        --status-bar-height: 2rem;
        --shell-bg: var(--color-zinc-100);
        --shell-main-bg: var(--color-zinc-50);
        --activity-bar-item-size: 3.25rem;
        --status-bar-bg: var(--color-zinc-100);
    }
`;
