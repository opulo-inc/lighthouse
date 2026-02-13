/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Given a URL, transforms it into a websocket URL. If the URL is relative, it will be resolved against the current
 * Window's URL.
 *
 * The protocol of the URL will be changed to "ws" or "wss" depending on the protocol in the original.
 *
 * For example, if the Window is at http://machine.local, calling
 * toWebSocketURL("/ws") would return "ws://machine.local/ws".
 */
export function toWebSocketURL(url: string | URL): URL {
    url = new URL(url, window.location.href);
    url.protocol = url.protocol === "https:" || url.protocol === "wss:" ? "wss:" : "ws:";
    return url;
}

/**
 * Options for the ReconnectingWebSocket.
 */
export type ReconnectingWebSocketOptions = {
    /** The number of milliseconds to wait before attempting to reconnect. Default: 200ms */
    reconnectInterval?: number;
    /** The maximum number of reconnection attempts before giving up. Default: 5 */
    maxReconnectAttempts?: number;
    /** Called every time the socket is connected. */
    onConnected?: () => void;
    /** Called every time the socket is disconnected. */
    onDisconnected?: (event: CloseEvent) => void;
    /** Called when the socket receives a message. */
    onMessage?: (event: MessageEvent) => void;
    /** Called after all reconnection attempts have failed. */
    onFailed?: () => void;
};

export type ReconnectingWebSocketStatus = "connecting" | "connected" | "failed";

/**
 * A websocket wrapper that provides automatic reconnection.
 */
export class ReconnectingWebSocket {
    public status: ReconnectingWebSocketStatus = "connecting";

    private _socket: WebSocket | null = null;
    private _explicitlyClosed: boolean = false;
    private _buffered: (string | ArrayBuffer | Blob)[] = [];

    constructor(
        public readonly url: URL,
        public readonly options: ReconnectingWebSocketOptions = {},
    ) {
        this.connect();
    }

    send(data: string | ArrayBuffer | Blob) {
        if (this.status == "failed") {
            throw new Error("Connection failed, cannot send data");
        }

        if (this.status !== "connected" || !this._socket) {
            this._buffered.push(data);
            return;
        }

        this._sendBuffered();

        this._socket.send(data);
    }

    close() {
        this._explicitlyClosed = true;
        this._socket?.close();
    }

    private _sendBuffered() {
        if (!this._buffered.length || !this._socket || this.status !== "connected") {
            return;
        }

        for (const data of this._buffered) {
            this._socket.send(data);
        }
        this._buffered = [];
    }

    private connect() {
        this.status = "connecting";
        const socket = new WebSocket(this.url);
        this._socket = socket;

        socket.onopen = () => {
            this.status = "connected";
            this._reconnectAttempts = 0;
            console.log(`websocket connected to ${this.url}`);
            this.options.onConnected?.();
            this._sendBuffered();
        };

        socket.onerror = (e: Event) => {
            console.log(`websocket error`, e);
        };

        socket.onclose = (e: CloseEvent) => {
            console.log(`websocket closed`, e);

            this._socket = null;
            this.status = "connecting";
            console.log(`websocket disconnected from ${this.url}`);
            this.options.onDisconnected?.(e);

            if (this._explicitlyClosed) {
                return;
            }

            this.reconnect();
        };

        socket.onmessage = (msg: MessageEvent) => {
            this.options.onMessage?.(msg);
        };
    }

    private _reconnectAttempts = 0;

    private reconnect() {
        const maxAttempts = this.options.maxReconnectAttempts ?? 5;
        const interval = this.options.reconnectInterval ?? 200;

        if (this._reconnectAttempts > maxAttempts) {
            console.error(`could not reconnect after ${this._reconnectAttempts} tries`);
            this.status = "failed";
            this.options.onFailed?.();
            return;
        }

        this._reconnectAttempts++;

        setTimeout(() => {
            void this.connect();
        }, interval);
    }
}
