/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ConnectionState } from "@glimmer/common/jsonrpc";
import { GlimmerElement } from "@glimmer/elements/base";
import "@glimmer/elements/icon";
import "@glimmer/elements/layout";
import "@glimmer/elements/message";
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
                font-size: 5rem;
            }

            code {
                font-size: 95%;
            }
        `,
    ];

    @dotProperty()
    public state: ConnectionState | undefined = "none";

    @dotProperty()
    public error: string | undefined;

    override render() {
        const content =
            this.state == "closed"
                ? html`<gl-message variant="danger">
                      <strong>Connection failed</strong><br />
                      Refresh the page to retry<br />
                      <code>${this.error}</code>
                  </gl-message>`
                : html`<gl-icon spin optical-size="xl"></gl-icon>
                      <div>connecting...</div>`;

        return html`<gl-center grow>
            <gl-stack align-items="center">${content}</gl-stack>
        </gl-center>`;
    }
}
