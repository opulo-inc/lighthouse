/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { Emitter } from "../events";
import { TransportError } from "./errors";
import type { Request, Response } from "./types";

export type StubCallback<T = unknown> = (request: Request<T>) => Response | void | Promise<Response | void>;

/**
 * A stub transport useful for testing.
 *
 * stub() can be used to quickly stub specific methods.
 * reply() and notify() can be used for sending responses and notifications.
 * onRequestSend() can be used to to listen for all requests.
 */

export class TransportStub {
    public closed: boolean = false;

    private _onReceived = new Emitter<Response>();
    onReceived = this._onReceived.event;

    protected _stubs: Map<string, StubCallback<unknown>> = new Map();

    close() {
        this.closed = true;
    }

    async send(request: Request<unknown>): Promise<void> {
        if (this.closed) {
            throw new TransportError("transport closed");
        }
        if (!request.method || !request.id) {
            throw new TransportError("invalid request");
        }

        const stub = this._stubs.get(request.method);

        if (!stub) {
            // this.reply({ id, method, error: { code: -1, message: "Method not stubbed" } });
            return;
        }

        const resp = await stub(request);
        this.reply({ id: request.id, method: request.method, ...resp });
    }

    stub<T>(method: string, callback: StubCallback<T>): IDisposable {
        this._stubs.set(method, callback as StubCallback<unknown>);

        return {
            dispose: () => {
                if (this._stubs.get(method) !== callback) {
                    return;
                }
                this._stubs.delete(method);
            },
        };
    }

    reply(response: Response) {
        this._onReceived.fire(response);
    }

    notify(notification: Request) {
        this._onReceived.fire(notification);
    }
}
