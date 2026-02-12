/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "../async";
import { CallError } from "./errors";
import type { Request, RequestParams, Response, ResponseWithError } from "./types";

/** Core JSON-RPC client logic */
export class Client {
    public pending: Map<number, PendingRecord> = new Map();
    public nextId: number = 0;

    public startRequest(method: string, params?: RequestParams): [Request<unknown>, DeferredPromise<unknown>] {
        const id = this.nextId++;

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

    public handleResponse(response: Response) {
        const id = response.id;

        if (id == null) {
            return "notification";
        }

        const pending = this.pending.get(id);

        if (!pending) {
            throw new Error(`Received response for unknown request id ${id}`);
        }

        this.pending.delete(id);

        const { promise } = pending;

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
