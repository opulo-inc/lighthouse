/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type RequestParams = Record<string, unknown>;

export type Request<T = RequestParams> = {
    id?: number;
    method?: string;
    params?: T;
};

export type Response<R = unknown, E = unknown> = {
    id: number;
    method: string;
    ts: number;
    result?: R;
    error?: Error<E>;
};

export type Notification<T = RequestParams> = {
    name: string;
    value: T;
    ts: number;
};

export type Error<T = unknown> = {
    code: number;
    message?: string;
    data?: T;
};

export type ResponseWithResult<R = unknown> = Response<R, never> & { result: R };
export type ResponseWithError<E = unknown> = Response<never, E> & { error: Error<E> };

export type NotificationCallback<T = unknown> = (payload: T, notification: Notification<T>) => void | Promise<void>;
