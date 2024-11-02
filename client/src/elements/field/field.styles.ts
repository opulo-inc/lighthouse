/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --error-msg-fg: var(--gl-input-error-msg-fg);
        --error-msg-bg: var(--gl-input-error-msg-bg);
        --error-msg-padding: var(--gl-input-padding);
        --gap: var(--gl-spacing-5);

        display: flex;
        flex-direction: column;
        gap: var(--gl-spacing-1);
        color: inherit;
    }

    [part][aria-hidden="true"] {
        display: none;
    }

    /* Label */

    [part="label"] {
        display: flex;
        gap: var(--gap);
    }
    [part="label-text"] {
        flex: 1;
    }
    [part="label-addons"] {
        display: flex;
        gap: var(--gl-spacing-2);
        align-items: center;
    }
    ::slotted(label) {
        align-self: center;
    }

    /* Validation message */

    [part="validation"] {
        margin-top: calc(var(--gl-spacing-1) * -1);
        padding: var(--error-msg-padding);
        color: var(--error-msg-fg);
        background: var(--error-msg-bg);
    }

    /* Controls */

    [part="control"] {
        display: flex;
        gap: var(--gap);
        align-items: flex-end;
    }

    /* Switch layout */

    :host([control-layout="switch"]) {
        flex-direction: row;
        align-items: center;

        & [part="label"] {
            flex: 1;
        }
    }

    /* Horizontal layout */

    :host([horizontal]) {
        flex-direction: row;
        gap: var(--gap);
        align-items: center;

        & [part="control"] {
            flex: 1;
        }
    }

    /* Combined layout */

    :host([control-layout="combined"]) {
        --gap: 1px;
    }
    :host([control-layout="combined"]) ::slotted(gl-button),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu) {
        --border-radius-left: 0;
        --border-radius-right: 0;
    }
    :host([control-layout="combined"]) ::slotted(gl-button:first-child),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu:first-child) {
        --border-radius-left: var(--gl-button-radius);
    }
    :host([control-layout="combined"]) ::slotted(gl-button:last-child),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu:last-child) {
        --border-radius-right: var(--gl-button-radius);
    }
`;
