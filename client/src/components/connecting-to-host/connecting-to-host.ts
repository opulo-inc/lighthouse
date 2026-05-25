/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReconnectingWebSocketStatus } from "@glimmer/common/websocket";
import { GlimmerElement } from "@glimmer/elements";
import { css, dotProperty, element, html } from "@glimmer/lit";

@element
export class GlConnectingToHost extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                width: 100%;
                height: 100%;
            }

            gl-icon[spin] {
                font-size: var(--size-80);
            }

            a {
                color: var(--color-white);
                text-decoration: underline;
            }
        `,
    ];

    @dotProperty()
    public status: ReconnectingWebSocketStatus = "connecting";

    @dotProperty()
    public error: string | undefined;

    override render() {
        const content = {
            connecting: html`<gl-icon spin optical-size="xl"></gl-icon>
                <div>connecting...</div>`,
            connected: html`<div>connected</div>`,
            failed: html`<gl-message variant="danger">
                <strong>Connection failed</strong><br />
                Refresh the page to retry,<br />
                or use <a href="/rescue">rescue mode</a> to troubleshoot.<br />
                <code>${this.error}</code>
            </gl-message>`,
        }[this.status];

        return html`<gl-center grow>
            <gl-stack align-items="center">${content}</gl-stack>
        </gl-center>`;
    }
}
