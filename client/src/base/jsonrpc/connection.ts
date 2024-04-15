/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";
import type { IDisposable } from "../disposable";
import { Emitter, type EventCallback } from "../events";

export type ConnectionState = "none" | "connecting" | "ready" | "closed";

export class Connection {
    public url: string;
    public maxReconnects: number = 3;
    public reconnectInterval: number = 200;
    public error: ConnectionError | null = null;
    public ready = new DeferredPromise<void>();

    protected _state: ConnectionState = "none";
    protected _onStateChange = new Emitter<ConnectionState>();
    public onStateChange = this._onStateChange.event;
    public get state() {
        return this._state;
    }
    protected _updateState(state: ConnectionState) {
        this._state = state;
        this._onStateChange.fire(this._state);
    }

    protected _onRequestSend = new Emitter<Request>();
    public onRequestSend = this._onRequestSend.event;
    protected _onResponseRecv = new Emitter<Response>();
    public onResponseRecv = this._onResponseRecv.event;
    protected _onNotification = new Emitter<Request>();
    public onNotification = this._onNotification.event;

    protected _idCount: number = 0;
    protected _pendingCalls: Map<number, DeferredPromise<any>> = new Map();
    protected _socket?: WebSocket;
    protected _log: (...data: any[]) => void;
    protected _reconnectAttempts = 0;

    constructor(url: string, log = console.log) {
        this.url = url;
        this._log = log;
    }

    get connected() {
        return (
            this._socket !== undefined &&
            this._socket.readyState == WebSocket.OPEN
        );
    }

    async connect() {
        this.ready = new DeferredPromise<void>();
        this._updateState("connecting");

        this._socket?.close();

        this._socket = new WebSocket(this.url);
        this._socket.onopen = () => {
            this._onSocketOpen();
        };
        this._socket.onerror = (event: Event) => {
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

    call(method: string, params?: RequestParams) {
        const promise = new DeferredPromise();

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
            this._log(`not connected, dropping call to ${method}`);
            return;
        }

        const request = {
            jsonrpc: "2.0",
            method: method,
            id: id,
            params: params,
        };

        const encoded = JSON.stringify(request);

        this._log("sending", encoded);
        this._socket.send(encoded);
        this._onRequestSend.fire(request);
    }

    protected _onSocketOpen() {
        this._log(`connected to ${this.url}`);
        this._reconnectAttempts = 0;
        this._updateState("ready");
        this.ready.resolve();
    }

    protected _onSocketError(err: Event) {
        this._log(`socket error`, err);
    }

    protected _onSocketClose(e: CloseEvent) {
        console.log("socket closed", e);

        this.error = new ConnectionError(e.code, e.reason);

        if (e.wasClean) {
            this._updateState("closed");
            return;
        }

        if (this._reconnectAttempts > this.maxReconnects) {
            this._log(
                `could not reconnect after ${this._reconnectAttempts} tries, last error: ${this.error.message}`,
            );
            this.ready.reject(this.error);
            this._updateState("closed");
            return;
        }

        this._reconnectAttempts++;

        setTimeout(() => {
            void this.connect();
        }, this.reconnectInterval);
    }

    protected _onSocketMessage(msg: MessageEvent<string>) {
        this._log(
            "received",
            msg.data.length > 80 ? msg.data.slice(0, 67) + "..." : msg.data,
        );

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
            this._log(`no request found for response ${id}`);
            return;
        }

        if (response.error) {
            promise.reject(
                new CallError(
                    response.error.code,
                    response.error.message ?? "",
                    response.error.data,
                ),
            );
        } else {
            promise.resolve(response.result);
        }
    }
}

/**
 * WebSocket close codes to reasons, see https://datatracker.ietf.org/doc/html/rfc6455#section-7.1.5
 */
const codeToReason = new Map<number, string>([
    [1000, "ok"],
    [1001, "going away"],
    [1002, "protocol error"],
    [1003, "unsupported data"],
    [1004, "reserved"],
    [1005, "reserved"],
    [1006, "abnormal closure"],
    [1007, "invalid text"],
    [1008, "policy violation"],
    [1009, "message too large"],
    [1010, "mandatory extension"],
    [1011, "internal error"],
    [1012, "service restart"],
    [1013, "try again later"],
    [1014, "bad gateway"],
]);

export class ConnectionError extends Error {
    constructor(
        public readonly code?: number,
        public reason?: string,
        options?: ErrorOptions,
    ) {
        if (!reason && code !== undefined) {
            reason = codeToReason.get(code);
            console.log(code, reason);
        }

        const message = `${code ?? "0000"}: ${reason || `unknown`}`;

        super(message, options);

        this.reason = reason;
    }
}

export class CallError extends Error {
    constructor(
        public code: number,
        public override message: string,
        public data?: unknown,
    ) {
        super(message, {});
    }
}

export type RequestParams = Array<unknown> | Record<string, unknown>;

export type Request = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    params?: RequestParams;
};

export type Response = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    result?: unknown;
    error?: {
        code: number;
        message?: string;
        data?: unknown;
    };
};
