/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --spacing: var(--field-spacing);
        --internal-spacing: var(--field-internal-spacing);
        --label-fg: var(--field-label-fg);
        --label-weight: var(--font-weight-bold);
        --caption-fg: var(--field-caption-fg);
        --caption-size: var(--field-caption-size);
        --validation-fg: var(--field-validation-fg);

        display: flex;
        flex-direction: column;
        gap: var(--spacing);
        color: inherit;
    }

    [part][aria-hidden="true"] {
        display: none;
    }

    /* Label */

    [part="label"] {
        display: flex;
        gap: var(--internal-spacing);
        color: var(--label-fg);
    }
    [part="label-text"] {
        flex: 1;
        font-weight: var(--label-weight);
    }
    [part="label-addons"] {
        display: flex;
        gap: var(--spacing-2);
        align-items: center;
    }
    ::slotted(label) {
        align-self: center;
        font-weight: var(--label-weight);
    }

    /* Caption */
    [part="caption"] {
        font-size: var(--caption-size);
        color: var(--caption-fg);
    }

    /* Validation message */

    [part="validation"] {
        font-size: var(--caption-size);
        color: var(--validation-fg);
    }

    /* Controls */

    [part="control"] {
        display: flex;
        gap: var(--internal-spacing);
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
        gap: var(--internal-spacing);
        align-items: center;

        & [part="control"] {
            flex: 1;
        }
    }

    /* Combined layout */

    :host([control-layout="combined"]) {
        & [part="control"] {
            --internal-spacing: 1px;
        }
    }
    :host([control-layout="combined"]) ::slotted(gl-button),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu) {
        --border-radius-left: 0;
        --border-radius-right: 0;
    }
    :host([control-layout="combined"]) ::slotted(gl-button:first-child),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu:first-child) {
        --border-radius-left: var(--button-radius);
    }
    :host([control-layout="combined"]) ::slotted(gl-button:last-child),
    :host([control-layout="combined"]) ::slotted(gl-dropdown-menu:last-child) {
        --border-radius-right: var(--button-radius);
    }
`;
