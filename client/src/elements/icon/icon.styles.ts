/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --font-opsz: 24;
        --font-grad: 0;
        --font-fill: 0;

        user-select: none;

        direction: ltr;
        display: inline-block;

        box-sizing: content-box;
        width: 1em;
        height: 1em;

        font-family: "Material Symbols Outlined";
        font-size: inherit;
        font-feature-settings: "liga";
        font-variation-settings:
            "opsz" var(--font-opsz),
            "GRAD" var(--font-grad),
            "FILL" var(--font-fill);
        font-weight: normal;
        font-style: normal;
        line-height: 1;
        color: inherit;
        text-transform: none;
        letter-spacing: normal;
        overflow-wrap: normal;
        white-space: nowrap;

        -webkit-font-smoothing: antialiased;
    }

    :host([emphasis="low"]) {
        --font-grad: -25;
    }

    :host([emphasis="high"]) {
        --font-grad: 200;
    }

    :host([fill]) {
        --font-fill: 1;
    }

    :host([optical-size="20dp"]),
    :host([optical-size="small"]),
    :host([optical-size="s"]) {
        --font-opsz: 20;
    }
    :host([optical-size="24dp"]),
    :host([optical-size="normal"]),
    :host([optical-size="medium"]),
    :host([optical-size="default"]),
    :host([optical-size="m"]) {
        --font-opsz: 24;
    }
    :host([optical-size="40dp"]),
    :host([optical-size="large"]),
    :host([optical-size="l"]) {
        --font-opsz: 40;
    }
    :host([optical-size="48dp"]),
    :host([optical-size="extra large"]),
    :host([optical-size="extra-large"]),
    :host([optical-size="xl"]) {
        --font-opsz: 48;
    }

    /* <gl-icon spin> styles */

    @keyframes spin {
        to {
            transform: rotate(360deg);
        }
    }

    :host([spin]) {
        animation: spin 1s linear infinite;
    }

    :host([spin]) slot:empty::before {
        /* Fallback to progress_activity (spinner) icon if no icon name is given */
        content: "progress_activity";
    }
`;
