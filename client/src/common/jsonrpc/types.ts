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
    onRequestSend: Event<Request<unknown>>;
    onResponseRecv: Event<Response<unknown, unknown>>;
    onNotification: Event<Request<unknown>>;
}

export interface IConnectionMethods {
    connect(): PromiseLike<void>;
    close(): void;
    call<T>(method: string, params?: RequestParams): Promise<T>;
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

export type Response<R = unknown, E = unknown> = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    result?: R;
    error?: Error<E>;
};

export type Error<T = unknown> = {
    code: number;
    message?: string;
    data?: T;
};

export type ResponseWithResult<R = unknown> = Response<R, never> & { result: R };
export type ResponseWithError<E = unknown> = Response<never, E> & { error: Error<E> };

export type Notification<T = unknown> = Response<T>;
export type NotificationCallback<T = unknown> = (payload: T, notification: Notification<T>) => void | Promise<void>;
