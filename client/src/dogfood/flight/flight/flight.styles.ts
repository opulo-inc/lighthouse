/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        width: 100%;
        height: 100%;
    }

    [part="status-badges"] {
        gl-badge {
            width: 100%;
            gap: 0.25em;
            height: 2.5em;
            align-items: center;
        }
    }

    gl-field[control-layout="switch"] {
        --spacing: var(--spacing-3);
        &::part(label-text) {
            font-weight: normal;
        }
    }
    gl-button[name="resume"],
    gl-button[name="pause"] {
        width: 12ch;
    }

    .overview {
        width: 100%;
        height: 100%;
    }
`;
