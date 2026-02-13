/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "../events";
import { ReconnectingWebSocket } from "../websocket";
import type { Notification, Response } from "./types";

export class WebSocketNotifications {
    private _channel = new Emitter<Notification>();
    channel = this._channel.event;

    constructor(public readonly ws: ReconnectingWebSocket) {
        ws.options.onMessage = (event: MessageEvent<string>) => {
            try {
                const data: unknown = JSON.parse(event.data);
                this._channel.fire(data as Response | Notification);
            } catch (err) {
                console.error("Failed to parse WebSocket message", err);
            }
        };
    }
}
