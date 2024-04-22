/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, html } from "lit";
import { customElement } from "lit/decorators.js";
import type { GlimmerHostConnectionState } from "../../../core/state";
import { GlimmerElement } from "../../internals/glimmer-element";
import { glimmerState } from "../../internals/glimmer-state";
import "../../internals/shoelace";

@customElement("gl-connecting-to-host")
export class GlConnectingToHost extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            :host {
                display: grid;
                width: 100%;
                height: 100%;
                align-items: center;
                justify-items: center;
                align-content: center;
                grid-auto-flow: row;
                gap: 1rem;
            }

            sl-spinner {
                font-size: 5rem;
                --track-width: 0.5rem;
            }
        `,
    ];

    @glimmerState("connection")
    protected _connectionState?: GlimmerHostConnectionState;

    override render() {
        const status = this._connectionState?.state ?? "connecting";

        if (status == "closed") {
            return html`<sl-alert variant="danger" open>
                <gl-icon slot="icon">error</gl-icon>
                <strong>Connection failed</strong><br />
                Refresh the page to retry<br />
                <code>${this._connectionState?.error}</code>
            </sl-alert>`;
        }

        return html`<sl-spinner></sl-spinner>
            <div>connecting...</div>`;
    }
}
