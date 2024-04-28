/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, css, customElement, html, property } from "@glimmer/base/lit";

@customElement("gl-list")
export class GlList extends LitElement {
    static override styles = css`
        :host {
            box-sizing: border-box;
            display: flex;
            flex-direction: column;
            background: var(--bg);
            --bg: transparent;
            --bg-odd: var(--sl-color-neutral-50);
            --bg-even: var(--sl-color-neutral-100);
            --bg-hover: var(--sl-color-neutral-0);
        }

        :host([spacing="none"]) {
            --spacing: 0;
        }
        :host([spacing="3xs"]) {
            --spacing: var(--sl-spacing-3x-small);
        }
        :host([spacing="2xs"]) {
            --spacing: var(--sl-spacing-2x-small);
        }
        :host([spacing="xs"]) {
            --spacing: var(--sl-spacing-x-small);
        }
        :host([spacing="s"]) {
            --spacing: var(--sl-spacing-small);
        }
        :host([spacing="m"]) {
            --spacing: var(--sl-spacing-medium);
        }
        :host([spacing="l"]) {
            --spacing: var(--sl-spacing-large);
        }
        :host([spacing="xl"]) {
            --spacing: var(--sl-spacing-x-large);
        }
        :host([spacing="2xl"]) {
            --spacing: var(--sl-spacing-2x-large);
        }
        :host([spacing="3xl"]) {
            --spacing: var(--sl-spacing-3x-large);
        }
        :host([spacing="4xl"]) {
            --spacing: var(--sl-spacing-4x-large);
        }

        :host([striped]) ::slotted(gl-list-item:nth-of-type(odd)) {
            background: var(--bg-odd);
        }
        :host([striped]) ::slotted(gl-list-item:nth-of-type(even)) {
            background: var(--bg-even);
        }
        :host([hoverable]) ::slotted(gl-list-item:hover) {
            background: var(--bg-hover);
        }
    `;

    @property({ type: Boolean })
    striped: boolean = false;

    @property({ type: Boolean })
    hoverable: boolean = false;

    @property({ type: String })
    spacing: "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "" = "";

    override render() {
        return html`<slot></slot>`;
    }
}

@customElement("gl-list-item")
export class GlListItem extends LitElement {
    static override styles = css`
        :host {
            display: block;
            padding-inline: var(--spacing);
            padding-block: var(--spacing);
        }
    `;

    override render() {
        return html`<slot></slot>`;
    }
}
