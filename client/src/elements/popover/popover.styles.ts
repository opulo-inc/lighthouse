/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --duration: var(--duration-s);

        scrollbar-width: thin;

        position: absolute;
        top: 0;
        left: 0;

        overflow: auto;

        width: max-content;
        margin: 0;
        padding: 0;

        background: transparent;
        border: none;

        transition:
            opacity var(--duration),
            display var(--duration) allow-discrete,
            overlay var(--duration) allow-discrete;
    }

    :host(:not(:popover-open)) {
        display: none;
        opacity: 0;
    }

    @starting-style {
        :host(:popover-open) {
            opacity: 0;
        }
    }
`;
