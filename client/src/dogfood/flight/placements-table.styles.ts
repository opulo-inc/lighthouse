/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        --color-not-started: var(--color-slate-700);
        --color-ok: var(--color-green-700);
        --color-warn: var(--color-orange-700);
        --color-error: var(--color-red-600);
        --color-in-progress: var(--color-cyan-600);
        --color-skipped: var(--color-orange-400);
    }

    .state-icon {
        color: var(--state-icon-color);
    }

    [data-placement-state="initial"],
    [data-board-state="not_started"] {
        --state-icon-color: var(--color-not-started);
    }
    [data-board-state="in_progress"] {
        --state-icon-color: var(--color-in-progress);
    }
    [data-board-outcome="partially_completed"],
    [data-board-outcome="skipped"],
    [data-placement-outcome="skipped"] {
        --state-icon-color: var(--color-warn);
    }
    [data-board-outcome="cancelled"],
    [data-placement-outcome="failed"],
    [data-placement-outcome="cancelled"] {
        --state-icon-color: var(--color-error);
    }
    [data-board-outcome="completed"],
    [data-placement-outcome="placed"] {
        --state-icon-color: var(--color-ok);
    }

    [data-placement-state$="failed"] {
        --state-icon-color: var(--color-warn);
    }

    [data-is-current] {
        --bg: var(--color-slate-200);
        --hover-bg: var(--color-slate-100);
    }
`;
