/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { Event } from "@glimmer/common/events";
import type { ConnectionError } from "./errors";

export type ConnectionState = "none" | "connecting" | "ready" | "closed";

export interface IConnectionProperties {
    url: string;
    error: ConnectionError | null;
    ready: PromiseLike<void>;
    state: ConnectionState;
    onStateChange: Event<ConnectionState>;
    readonly connected: boolean;
}

export interface IConnectionEvents {
    onRequestSend: Event<Request>;
    onResponseRecv: Event<Response>;
    onNotification: Event<Request>;
}

export interface IConnectionMethods {
    connect(): PromiseLike<void>;
    close(): void;
    call<T>(method: string, params?: RequestParams): PromiseLike<T>;
    subscribe<T>(name: string, callback: NotificationCallback<T>): IDisposable;
}

export type IConnection = IConnectionProperties & IConnectionEvents & IConnectionMethods;

export type RequestParams = Array<unknown> | Record<string, unknown>;

export type Request<T = RequestParams> = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    params?: T;
};

export type Response<T = unknown> = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    result?: T;
    error?: {
        code: number;
        message?: string;
        data?: unknown;
    };
};

export type Notification<T = unknown> = Response<T>;
export type NotificationCallback<T = unknown> = (payload: T, notification: Notification<T>) => void | Promise<void>;
