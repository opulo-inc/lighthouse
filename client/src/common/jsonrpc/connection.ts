/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "@glimmer/common/async";
import { ConnectionBase } from "./common";
import { Client } from "./core";
import { ConnectionError } from "./errors";
import type { IConnection, Request, RequestParams, Response } from "./types";

type LogCallback = (...data: unknown[]) => void;

export class WebSocketConnection extends ConnectionBase implements IConnection {
    public maxReconnects: number = 3;
    public reconnectInterval: number = 200;

    protected _socket?: WebSocket;
    protected _reconnectAttempts = 0;
    protected _log: LogCallback | undefined;

    protected _client: Client = new Client();

    constructor(url: string, log?: LogCallback) {
        super();
        this.url = url;
        this._log = log;
    }

    override get connected() {
        return this._socket !== undefined && this._socket.readyState == WebSocket.OPEN;
    }

    async connect() {
        this.ready = new DeferredPromise<void>();
        this.state = "connecting";

        this._socket?.close();

        this._socket = new WebSocket(this.url);
        this._socket.onopen = () => {
            this._onSocketOpen();
        };
        this._socket.onerror = (event: globalThis.Event) => {
            this._onSocketError(event);
        };
        this._socket.onclose = (event: CloseEvent) => {
            this._onSocketClose(event);
        };
        this._socket.onmessage = (msg: MessageEvent<string>) => {
            this._onSocketMessage(msg);
        };

        return this.ready;
    }

    close() {
        this._socket?.close();
    }

    call<T>(method: string, params?: RequestParams): Promise<T> {
        if (!this.connected) {
            const promise = new DeferredPromise<T>();
            promise.reject(new ConnectionError(undefined, "not connected"));
            return promise;
        }

        return this._sendRequest(method, params ?? []) as Promise<T>;
    }

    /* Internal methods */

    protected _sendRequest(method: string, params: RequestParams) {
        if (!this._socket) {
            throw new Error("WebSocket is not initialized");
        }

        const [request, promise] = this._client.startRequest(method, params);

        const encoded = JSON.stringify(request);

        this._log?.("sending", encoded);
        this._socket.send(encoded);
        this._onRequestSend.fire(request);

        return promise;
    }

    protected _onSocketOpen() {
        this._log?.(`connected to ${this.url}`);
        this._reconnectAttempts = 0;
        this.state = "ready";
        this.ready.resolve();
    }

    protected _onSocketError(err: globalThis.Event) {
        this._log?.(`socket error`, err);
    }

    protected _onSocketClose(e: CloseEvent) {
        this._log?.("socket closed", e);

        this.error = new ConnectionError(e.code, e.reason);

        if (e.wasClean) {
            this.state = "closed";
            return;
        }

        if (this._reconnectAttempts > this.maxReconnects) {
            this._log?.(
                `could not reconnect after ${this._reconnectAttempts} tries, last error: ${this.error.message}`,
            );
            this.ready.reject(this.error);
            this.state = "closed";
            return;
        }

        this._reconnectAttempts++;

        setTimeout(() => {
            void this.connect();
        }, this.reconnectInterval);
    }

    protected _onSocketMessage(msg: MessageEvent<string>) {
        this._log?.("received", msg.data.length > 80 ? msg.data.slice(0, 67) + "..." : msg.data);

        const response = JSON.parse(msg.data) as Response;

        const result = this._client.handleResponse(response);

        if (result === "notification") {
            this._onNotification.fire(response as Request);
            return;
        }

        this._onResponseRecv.fire(response);
    }
}
