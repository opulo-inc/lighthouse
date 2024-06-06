/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        display: grid;
        grid-template:
            "title title" min-content
            "activity main" 1fr
            "status status" min-content / min-content 1fr;

        width: 100%;
        height: 100%;
        overflow: hidden;
        background: var(--color-black);
    }

    ::slotted(gl-title-bar) {
        grid-area: title;
    }

    ::slotted(gl-activity-bar) {
        grid-area: activity;
    }

    ::slotted(gl-status-bar) {
        grid-area: status;
    }

    main {
        grid-area: main;
        width: 100%;
        height: 100%;
        overflow: auto;
    }
`;
