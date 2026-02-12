/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "../disposable";
import { Notifications, Requests } from "./core";
import type { Notification, NotificationCallback, Request, RequestParams, Response } from "./types";

export type ITransport = {
    send(request: Request<unknown>): Promise<void>;
    onReceived(callback: (response: Response<unknown> | Notification<unknown>) => void): void;
};

export class Client {
    protected _requests: Requests = new Requests();
    protected _notifications: Notifications = new Notifications();

    constructor(
        public readonly url: URL,
        public readonly transport: ITransport,
    ) {
        transport.onReceived((response) => {
            if (this._notifications.handleNotification(response)) {
                return;
            }
            this._requests.handleResponse(response);
        });
    }

    async call<T>(method: string, params?: RequestParams): Promise<T> {
        const { transport, _requests } = this;

        const [request, promise] = _requests.startRequest(method, params);

        try {
            await transport.send(request);
        } catch (err) {
            if (!_requests.handleRequestError(request, err)) {
                throw err;
            }
        }

        return promise as Promise<T>;
    }

    subscribe<T>(name: string, callback: NotificationCallback<T>): IDisposable {
        return this._notifications.subscribe(name, callback);
    }
}
