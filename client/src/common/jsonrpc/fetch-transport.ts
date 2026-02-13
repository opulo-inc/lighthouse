/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { TransportError } from "./errors";
import type { Request, Response } from "./types";

/** Narrower interface to fetch */
type IFetch = (url: URL, requestInit: RequestInit) => Promise<globalThis.Response>;

export class FetchTransport {
    constructor(
        public readonly url: URL,
        /**
         * If true, the method name will be appended to the URL path, e.g. /rpc/methodName, which isn't used by the
         * host but is useful for debugging and logging.
         * */
        public readonly useMethodPath: boolean = true,
        public readonly fetchImpl: IFetch = (...args) => fetch(...args),
    ) {}

    async send(request: Request<unknown>): Promise<Response<unknown>> {
        const data = JSON.stringify(request);
        let url = this.url;

        if (this.useMethodPath && request.method) {
            url = new URL(request.method, `${url.href}/`);
        }

        const resp = await this.fetchImpl(url, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: data,
        });

        // The host should return 200, even for RPC errors. If it returns an error status, that indicates something
        // very wrong, so we should throw an error instead of trying to parse the response.
        if (!resp.ok) {
            throw new TransportError(`Unexpected HTTP error ${resp.status}: ${resp.statusText}`);
        }

        const rpcResp = (await resp.json()) as Response;

        return rpcResp;
    }
}
