/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        display: grid;
        grid-template-columns: max-content 1fr;
        width: 100%;
        height: 100%;
    }

    nav {
        overflow-y: scroll;
        background: rgba(25 25 25 / 100%);
    }

    nav,
    main {
        padding: 1rem;
    }

    main {
        overflow-y: auto;
        width: 100%;
        height: 100%;
        background-color: var(--color-zinc-50);
    }

    *:not(:defined) {
        outline: 3px solid magenta;
    }
`;
