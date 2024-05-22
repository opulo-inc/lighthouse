/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ConnectionState } from "@glimmer/base/jsonrpc";
import { css, customElement, html, property } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../../elements/icon";
import "../../elements/layout";

@customElement("gl-connecting-to-host")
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

            sl-alert {
                text-align: left;
            }
        `,
    ];

    @property({ attribute: false })
    public state: ConnectionState | undefined = "none";

    @property({ attribute: false })
    public error: string | undefined;

    override render() {
        const content =
            this.state == "closed"
                ? html`<sl-alert variant="danger" open>
                      <gl-icon slot="icon">error</gl-icon>
                      <strong>Connection failed</strong><br />
                      Refresh the page to retry<br />
                      <code>${this.error}</code>
                  </sl-alert>`
                : html`<gl-icon spin optical-size="xl"></gl-icon>
                      <div>connecting...</div>`;

        return html`<gl-center grow>
            <gl-stack align-items="center">${content}</gl-stack>
        </gl-center>`;
    }
}
