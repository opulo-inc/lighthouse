/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";
import type { IDisposable } from "../disposable";
import { type EventCallback } from "../events";
import { ConnectionBase } from "./common";
import { CallError, ConnectionError } from "./errors";
import type { IConnection, Request, RequestParams, Response } from "./types";

type LogCallback = (...data: unknown[]) => void;

export class Connection extends ConnectionBase implements IConnection {
    public maxReconnects: number = 3;
    public reconnectInterval: number = 200;

    protected _idCount: number = 0;
    protected _pendingCalls: Map<number, DeferredPromise<any>> = new Map();
    protected _socket?: WebSocket;
    protected _reconnectAttempts = 0;
    protected _log: LogCallback | undefined;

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
        const promise = new DeferredPromise<T>();

        if (!this.connected) {
            promise.reject(new ConnectionError(undefined, "not connected"));
            return promise;
        }

        const id = ++this._idCount;
        this._pendingCalls.set(id, promise);

        this._sendRequest(id, method, params ?? []);

        return promise;
    }

    subscribe(name: string, callback: EventCallback<Request>): IDisposable {
        return this.onNotification((notification) => {
            if (notification.method == name) {
                callback(notification);
            }
        });
    }

    /* Internal methods */

    protected _sendRequest(id: number, method: string, params: RequestParams) {
        if (!this._socket) {
            this._log?.(`not connected, dropping call to ${method}`);
            return;
        }

        const request = {
            jsonrpc: "2.0",
            method: method,
            id: id,
            params: params,
        };

        const encoded = JSON.stringify(request);

        this._log?.("sending", encoded);
        this._socket.send(encoded);
        this._onRequestSend.fire(request);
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

        this._onResponseRecv.fire(response);

        const id = response["id"];

        if (id === null || id === undefined) {
            this._onNotification.fire(response as Request);
            return;
        }

        const promise = this._pendingCalls.get(id);
        this._pendingCalls.delete(id);

        if (!promise) {
            this._log?.(`no request found for response ${id}`);
            return;
        }

        if (response.error) {
            promise.reject(new CallError(response.error.code, response.error.message ?? "", response.error.data));
        } else {
            promise.resolve(response.result);
        }
    }
}
