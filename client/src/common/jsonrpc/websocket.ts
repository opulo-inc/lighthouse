/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "../events";
import { ReconnectingWebSocket } from "../websocket";
import type { Notification, Request, Response } from "./types";

export class WebSocketTransport {
    private _onReceived = new Emitter<Response | Notification>();
    onReceived = this._onReceived.event;

    constructor(public readonly ws: ReconnectingWebSocket) {
        ws.options.onMessage = (event: MessageEvent<string>) => {
            try {
                const data: unknown = JSON.parse(event.data);
                this._onReceived.fire(data as Response | Notification);
            } catch (err) {
                console.error("Failed to parse WebSocket message", err);
            }
        };
    }

    // eslint-disable-next-line @typescript-eslint/require-await
    async send(request: Request<unknown>): Promise<void> {
        const data = JSON.stringify(request);
        this.ws.send(data);
    }
}
