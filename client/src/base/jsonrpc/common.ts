/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { DeferredPromise } from "../async";
import { Emitter } from "../events";
import type { ConnectionError } from "./errors";
import type { ConnectionState, IConnectionEvents, IConnectionProperties, Request, Response } from "./types";

export class ConnectionBase implements IConnectionProperties, IConnectionEvents {
    protected _onRequestSend = new Emitter<Request>();
    public onRequestSend = this._onRequestSend.event;
    protected _onResponseRecv = new Emitter<Response>();
    public onResponseRecv = this._onResponseRecv.event;
    protected _onNotification = new Emitter<Request>();
    public onNotification = this._onNotification.event;
    protected _onStateChange = new Emitter<ConnectionState>();
    public onStateChange = this._onStateChange.event;

    private _state: ConnectionState = "none";
    public get state() {
        return this._state;
    }
    protected set state(state: ConnectionState) {
        this._state = state;
        this._onStateChange.fire(this._state);
    }

    url: string = "";
    error: ConnectionError | null = null;
    ready: DeferredPromise<void> = new DeferredPromise<void>();
    get connected(): boolean {
        return this.state == "ready";
    }
}
