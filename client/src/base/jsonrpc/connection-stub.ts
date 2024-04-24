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

/**
 * A stub connection useful for testing.
 *
 * stub() can be used to quickly stub specific methods.
 * reply() and notify() can be used for sending responses and notifications.
 * onRequestSend() can be used to to listen for all requests.
 */
export class ConnectionStub extends ConnectionBase implements IConnection {
    public override url = "http://stub";

    protected _idCount: number = 0;
    protected _pendingCalls: Map<number, DeferredPromise<any>> = new Map();

    constructor() {
        super();
    }

    async connect() {
        this.ready = new DeferredPromise<void>();
        this.state = "ready";
        this.ready.resolve();
        return this.ready;
    }

    close() {
        this.state = "closed";
    }

    call<T>(method: string, params?: RequestParams): Promise<T> {
        const promise = new DeferredPromise<T>();

        if (!this.connected) {
            promise.reject(new ConnectionError(undefined, "not connected"));
            return promise;
        }

        const id = ++this._idCount;
        this._pendingCalls.set(id, promise);

        params ??= [];
        this._onRequestSend.fire({ id, method, params: params });

        return promise;
    }

    stub(method: string, callback: (request: Request) => Response): IDisposable {
        return this.onRequestSend((req: Request) => {
            if (req.method == method) {
                const resp = callback(req);
                resp.id = req.id ?? -1;
                resp.method = req.method;
                this.reply(resp);
            }
        });
    }

    reply(response: Response) {
        const promise = this._pendingCalls.get(response.id ?? -1);
        this._pendingCalls.delete(response.id ?? -1);

        this._onResponseRecv.fire(response);

        if (!promise) {
            return false;
        }

        if (response.error) {
            promise.reject(new CallError(response.error.code, response.error.message ?? "", response.error.data));
        } else {
            promise.resolve(response.result);
        }

        return true;
    }

    notify(request: Request) {
        this._onNotification.fire(request);
    }

    subscribe(name: string, callback: EventCallback<Request>): IDisposable {
        return this.onNotification((notification) => {
            if (notification.method == name) {
                callback(notification);
            }
        });
    }
}
