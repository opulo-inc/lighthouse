/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "../disposable";
import { Event, type EventCallback } from "../events";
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
    subscribe(name: string, callback: EventCallback<Request>): IDisposable;
}

export type IConnection = IConnectionProperties & IConnectionEvents & IConnectionMethods;

export type RequestParams = Array<unknown> | Record<string, unknown>;

export type Request = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    params?: RequestParams;
};

export type Response = {
    jsonrpc?: string;
    id?: number;
    method?: string;
    result?: unknown;
    error?: {
        code: number;
        message?: string;
        data?: unknown;
    };
};
