/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";

export class Connection {
    public url: string;
    public maxReconnects: number = 5;
    public reconnectInterval: number = 1000;
    public error: string | undefined;
    public ready = new DeferredPromise<void>();

    protected idCount: number = 0;

    protected pendingCalls: Map<number, DeferredPromise<any>> = new Map();
    protected socket?: WebSocket;
    protected log: (...data: any[]) => void;
    protected reconnectAttempts = 0;

    constructor(url: string, log = console.log) {
        this.url = url;
        this.log = log;
    }

    get connected() {
        return (
            this.socket !== undefined &&
            this.socket.readyState == WebSocket.OPEN
        );
    }

    connect() {
        this.ready = new DeferredPromise<void>();

        this.socket?.close();

        this.socket = new WebSocket(this.url);
        this.socket.onopen = () => this.onConnect();
        this.socket.onerror = (event: Event) => this.onError(event);
        this.socket.onclose = (event: CloseEvent) => this.onClose(event);
        this.socket.onmessage = (msg: MessageEvent<string>) => {
            this.onMessage(msg);
        };
    }

    close() {
        this.socket?.close();
    }

    call(method: string, params: any) {
        const promise = new DeferredPromise();

        if (!this.connected) {
            promise.reject(new ConnectionError("not connected"));
            return promise;
        }

        const id = ++this.idCount;
        this.pendingCalls.set(id, promise);

        this.sendRequest(id, method, params);

        return promise;
    }

    /* Internal methods */

    protected sendRequest(id: number, method: string, params: unknown) {
        if (!this.socket) {
            this.log(`not connected, dropping call to ${method}`);
            return;
        }

        const body = {
            jsonrpc: "2.0",
            method: method,
            id: id,
            params: params,
        };

        const encoded = JSON.stringify(body);

        this.log("sending", encoded);
        this.socket.send(encoded);
    }

    protected onConnect() {
        this.log(`connected to ${this.url}`);
        this.reconnectAttempts = 0;
        this.ready.resolve();
    }

    protected onError(err: Event | Error) {
        if (!(err instanceof Error)) {
            err = Error(`${err.type}`);
        }
        this.log(`socket error`, err);
        this.ready.reject(err);
        this.close();
    }

    protected onClose(e: CloseEvent) {
        if (e.wasClean) {
            return;
        }

        if (this.reconnectAttempts > this.maxReconnects) {
            this.log(
                `could not reconnect after ${this.reconnectAttempts} tries`,
            );
            this.error = e.reason;
            return;
        }

        this.reconnectAttempts++;

        setTimeout(() => {
            this.connect();
        }, this.reconnectInterval);
    }

    protected onMessage(msg: MessageEvent<string>) {
        this.log(
            "received",
            msg.data.length > 80 ? msg.data.slice(0, 67) + "..." : msg.data,
        );

        const response = JSON.parse(msg.data) as Response;

        const id = response["id"];

        if (id === null || id === undefined) {
            // TODO: Handle notifications
            this.log(`unknown notification: ${response["method"]}`);
            return;
        }

        const promise = this.pendingCalls.get(id);
        this.pendingCalls.delete(id);

        if (!promise) {
            this.log(`no request found for response ${id}`);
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

export class ConnectionError extends Error {
    constructor(reason?: string, options?: ErrorOptions) {
        super(reason, options);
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

type Response = {
    id?: number;
    method?: string;
    result?: unknown;
    error?: {
        code: number;
        message?: string;
        data?: unknown;
    };
};
