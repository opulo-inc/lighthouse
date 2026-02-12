/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";
import type { IDisposable } from "../disposable";
import { Emitter } from "../events";
import { CallError } from "./errors";
import type { Notification, NotificationCallback, Request, RequestParams, Response, ResponseWithError } from "./types";

/** Core JSON-RPC client logic */

export class Requests {
    public pending: Map<number, PendingRecord> = new Map();
    public nextId: number = 0;

    public startRequest(method: string, params?: RequestParams): [Request<unknown>, DeferredPromise<unknown>] {
        const id = ++this.nextId;

        const request: Request<unknown> = {
            jsonrpc: "2.0",
            method,
            id,
            params,
        };

        const promise = new DeferredPromise<unknown>();

        this.pending.set(id, { method, promise });

        return [request, promise];
    }

    private _pop(id: number | null | undefined): PendingRecord {
        id ??= -1;
        const pending = this.pending.get(id ?? -1);

        if (!pending) {
            throw new Error(`Unknown request id ${id}`);
        }

        this.pending.delete(id);

        return pending;
    }

    public handleRequestError(request: Request<unknown>, error: unknown): boolean {
        const { promise } = this._pop(request.id);
        promise.reject(error as Error);
        return true;
    }

    public handleResponse(response: Response<unknown>): "notification" | "error" | "response" {
        const id = response.id;

        if (id == null) {
            return "notification";
        }

        const { promise } = this._pop(id);

        if (isResponseWithError(response)) {
            promise.reject(createErrorFromResponse(response));
            return "error";
        } else {
            promise.resolve(response.result);
            return "response";
        }
    }
}

type PendingRecord = {
    method: string;
    promise: DeferredPromise<any>;
};

export function isResponseWithError(response: Response): response is ResponseWithError {
    return response.error != null && response.error != undefined;
}

export function createErrorFromResponse(response: ResponseWithError): CallError {
    return new CallError(
        response.method ?? "unknown",
        response.error.code,
        response.error.message ?? "",
        response.error.data,
    );
}

export class Notifications {
    private emitter = new Emitter<Request<unknown>>();

    public handleNotification(notification: Request<unknown>): boolean {
        if (notification.id) {
            return false;
        }

        this.emitter.fire(notification);

        return true;
    }

    subscribe<T>(name: string, callback: NotificationCallback<T>): IDisposable {
        return this.emitter.event(async (notification) => {
            if (notification.method == name) {
                await callback(notification.params as T, notification as Notification<T>);
            }
        });
    }
}
