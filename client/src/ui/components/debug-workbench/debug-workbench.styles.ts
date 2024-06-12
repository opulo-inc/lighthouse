/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        height: 100%;
        display: flex;
        flex-direction: column;
    }

    gl-sidenav {
        width: 15ch;
    }

    .container {
        display: grid;
        grid-template: auto / min-content 1fr;
        flex: 1;
        overflow: hidden;
    }

    .nav {
        padding: var(--gl-spacing-3);
        /* background: var(--color-zinc-50); */
        border-right: 1px solid var(--gl-shell-bg);
    }

    .outlet {
        height: 100%;
        overflow: auto;
    }
`;
