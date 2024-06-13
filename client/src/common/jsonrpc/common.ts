/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { DeferredPromise } from "@glimmer/common/async";
import type { IDisposable } from "@glimmer/common/disposable";
import { Emitter, Event } from "@glimmer/common/events";
import { observable } from "@glimmer/common/observable";
import type { ConnectionError } from "./errors";
import type {
    ConnectionState,
    IConnectionEvents,
    IConnectionProperties,
    Notification,
    NotificationCallback,
    Request,
    Response,
} from "./types";

export class ConnectionBase implements IConnectionProperties, IConnectionEvents {
    protected _onRequestSend = new Emitter<Request>();
    public onRequestSend = this._onRequestSend.event;
    protected _onResponseRecv = new Emitter<Response>();
    public onResponseRecv = this._onResponseRecv.event;
    protected _onNotification = new Emitter<Request>();
    public onNotification = this._onNotification.event;

    @observable()
    public state: ConnectionState = "none";
    onStateChange!: Event<ConnectionState>;

    url: string = "";
    error: ConnectionError | null = null;
    ready: DeferredPromise<void> = new DeferredPromise<void>();
    get connected(): boolean {
        return this.state == "ready";
    }

    subscribe<T>(name: string, callback: NotificationCallback<T>): IDisposable {
        return this.onNotification(async (notification) => {
            if (notification.method == name) {
                await callback(notification.params as T, notification as Notification<T>);
            }
        });
    }
}
