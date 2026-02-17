/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "../disposable";
import { Notifications, Requests } from "./core";
import type { Notification, NotificationCallback, Request, RequestParams, Response } from "./types";

export type ITransport = {
    readonly url: URL;
    send(request: Request<unknown>): Promise<Response<unknown>>;
};

export type INotificationsChannel = (callback: (notificiation: Notification<unknown>) => void) => void;

export class Client {
    protected _requests: Requests = new Requests();
    protected _notifications: Notifications = new Notifications();

    constructor(
        public readonly transport: ITransport,
        public readonly notificationsChannel?: INotificationsChannel,
    ) {
        notificationsChannel?.((notificaton) => {
            this._notifications.handleNotification(notificaton);
        });
    }

    public get url(): URL {
        return this.transport.url;
    }

    async call<T>(method: string, params?: RequestParams): Promise<T> {
        const { transport, _requests } = this;

        const [request, promise] = _requests.startRequest(method, params);

        try {
            const response = await transport.send(request);
            this._requests.handleResponse(response);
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
