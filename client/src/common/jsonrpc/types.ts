/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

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

export type Notification<T = unknown> = Request<T>;
export type NotificationCallback<T = unknown> = (payload: T, notification: Notification<T>) => void | Promise<void>;
