/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { Emitter } from "../events";
import { TransportError } from "./errors";
import type { Notification, Request, Response } from "./types";

export type PartialResponse = Partial<Response>;
export type StubCallback<T = unknown> = (
    request: Request<T>,
) => PartialResponse | void | Promise<PartialResponse | void>;

/**
 * A stub transport useful for testing.
 *
 * `stub()` can be used to provide implementations for specific methods.
 * `notify()` can be used for sending notifications.
 *
 */
export class StubTransport {
    public readonly url = new URL("stub://");

    private _channel = new Emitter<Notification>();
    channel = this._channel.event;

    protected _stubs: Map<string, StubCallback<unknown>> = new Map();

    async send(request: Request<unknown>): Promise<Response<unknown>> {
        if (!request.method || !request.id) {
            throw new TransportError("invalid request");
        }

        const stub = this._stubs.get(request.method);

        if (!stub) {
            return this._makeResponse(request, { error: { code: -1, message: "Method not stubbed" } });
        }

        const resp = await stub(request);

        return this._makeResponse(request, resp ?? {});
    }

    private _makeResponse(request: Request<unknown>, resp: PartialResponse): Response {
        return { id: request.id ?? -1, method: request.method ?? "", ...resp, ts: 0 };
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

    notify(notification: Notification) {
        this._channel.fire(notification);
    }
}
