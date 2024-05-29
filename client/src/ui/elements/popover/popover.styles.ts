/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host {
        position: absolute;
        top: 0;
        left: 0;
        width: max-content;
        padding: 0;
        margin: 0;
        overflow: auto;
        border: none;
        scrollbar-width: thin;
        transition:
            opacity var(--duration),
            display var(--duration) allow-discrete,
            overlay var(--duration) allow-discrete;

        --duration: var(--gl-duration-s);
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
