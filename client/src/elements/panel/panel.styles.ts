/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";

export default css`
    :host {
        --bg: var(--variant-bg, var(--color-zinc-50));
        --padding: var(--spacing-4) var(--spacing-4);
        --border-color: var(--variant-border, var(--color-zinc-200));
        --divider: 1px solid var(--border-color);

        display: flex;

        width: fit-content;
        border: 1px solid var(--border-color);
        border-radius: var(--radius-m);

        background: var(--bg);
    }

    [part="base"] {
        display: flex;
        flex-direction: column;
        width: 100%;
        height: 100%;
    }

    [part="header"] {
        display: flex;
        gap: 0.5em;
        align-items: center;

        padding: var(--padding);
        border-bottom: var(--divider);

        [part="actions"] {
            display: flex;
            align-items: center;
        }
    }

    [part="label"] {
        font-weight: var(--font-weight-bold);
    }

    [part="body"] {
        overflow: auto;
        flex: 1;
        padding: var(--padding);
    }

    [part="footer"] {
        display: flex;
        flex-direction: column;
        padding: var(--padding);
        border-top: var(--divider);
    }

    .spacer {
        flex: 1;
    }

    :host([variant="primary"]) {
        --variant-bg: var(--color-primary-100);
        --variant-border: var(--color-primary-50);
    }
    :host([variant="secondary"]) {
        --variant-bg: var(--color-secondary-100);
        --variant-border: var(--color-secondary-50);
    }
    :host([variant="accent"]) {
        --variant-bg: var(--color-accent-100);
        --variant-border: var(--color-accent-50);
    }
    :host([variant="danger"]) {
        --variant-bg: var(--color-danger-100);
        --variant-border: var(--color-danger-50);
    }
    :host([variant="success"]) {
        --variant-bg: var(--color-success-100);
        --variant-border: var(--color-success-50);
    }
`;
