/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: flex;
        flex-direction: column;
        height: 100%;
    }

    gl-sidenav {
        width: 15ch;
    }

    .container {
        display: grid;
        flex: 1;
        grid-template: auto / min-content 1fr;
        overflow: hidden;
    }

    .nav {
        padding: var(--gl-spacing-3);
        border-right: 1px solid var(--gl-shell-bg);
    }

    .outlet {
        height: 100%;
        overflow: auto;
    }
`;
