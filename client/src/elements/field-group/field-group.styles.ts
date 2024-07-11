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
        box-sizing: border-box;
    }

    [part="label"] {
        display: flex;
    }

    [part="label-suffix"] {
        margin-inline-start: auto;
    }

    [part="fields"] {
        display: flex;
        gap: var(--gap, var(--spacing));
        align-items: flex-end;
    }

    [part="error"] {
        padding: var(--gl-input-padding);
        color: var(--gl-input-error-msg-fg);
        background: var(--gl-input-error-msg-bg);
    }

    ::slotted(gl-text-field) {
        flex: 1;
    }

    :host([split]) {
        --gap: 1px;
    }

    :host([split]) ::slotted(gl-button),
    :host([spacing="none"]) ::slotted(gl-button),
    :host([split]) ::slotted(gl-dropdown-menu) {
        --border-radius-left: 0;
        --border-radius-right: 0;
    }
    :host([split]) ::slotted(gl-button:first-child),
    :host([spacing="none"]) ::slotted(gl-button:first-child),
    :host([split]) ::slotted(gl-dropdown-menu:first-child) {
        --border-radius-left: var(--gl-button-radius);
    }
    :host([split]) ::slotted(gl-button:last-child),
    :host([spacing="none"]) ::slotted(gl-button:last-child),
    :host([split]) ::slotted(gl-dropdown-menu) {
        --border-radius-right: var(--gl-button-radius);
    }
`;
