/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
    }

    table {
        table-layout: fixed;

        tr {
            .progress-marker {
                width: 6ch;
            }

            .nozzle {
                width: 10ch;
            }

            .x,
            .y,
            .rotation {
                width: 10ch;
            }
            .status {
                width: 12ch;
            }
            .actions {
                width: 20ch;
            }
        }

        .marker-icon {
            color: var(--color-cyan-700);
        }

        .state-icon {
            color: var(--state-icon-color);
        }

        [data-placement-state="initial"] {
            --state-icon-color: var(--color-slate-700);
        }
        [data-placement-state$="failed"] {
            --state-icon-color: var(--color-orange-700);
        }
        [data-placement-outcome="failed"],
        [data-placement-outcome="cancelled"] {
            --state-icon-color: var(--color-red-600);
        }
        [data-placement-outcome="placed"] {
            --state-icon-color: var(--color-green-700);
        }
        [data-is-current] {
            --bg: var(--color-slate-200);
            --hover-bg: var(--color-slate-100);
        }
    }
`;
