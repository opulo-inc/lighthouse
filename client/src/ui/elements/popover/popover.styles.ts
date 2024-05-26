/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/base/lit";

export default css`
    :host([popover]) {
        margin: 0;
        border: none;
        padding: 0;
        overflow: auto;
        position: absolute;
        width: max-content;
        top: 0;
        left: 0;
        scrollbar-width: thin;
        transition:
            opacity 150ms,
            display 150ms allow-discrete;
    }

    :host([popover]:not(:popover-open)) {
        display: none;
        opacity: 0;
    }

    @starting-style {
        :host([popover]:popover-open) {
            opacity: 0;
        }
    }
`;
