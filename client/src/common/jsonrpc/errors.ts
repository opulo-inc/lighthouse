/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * WebSocket close codes to reasons, see https://datatracker.ietf.org/doc/html/rfc6455#section-7.1.5
 */
const codeToReason = new Map<number, string>([
    [1000, "ok"],
    [1001, "going away"],
    [1002, "protocol error"],
    [1003, "unsupported data"],
    [1004, "reserved"],
    [1005, "reserved"],
    [1006, "abnormal closure"],
    [1007, "invalid text"],
    [1008, "policy violation"],
    [1009, "message too large"],
    [1010, "mandatory extension"],
    [1011, "internal error"],
    [1012, "service restart"],
    [1013, "try again later"],
    [1014, "bad gateway"],
]);

export class ConnectionError extends Error {
    constructor(
        public readonly code?: number,
        public reason?: string,
        options?: ErrorOptions,
    ) {
        if (!reason && code !== undefined) {
            reason = codeToReason.get(code);
            console.log(code, reason);
        }

        const message = `${code ?? "0000"}: ${reason || `unknown`}`;

        super(message, options);

        this.reason = reason;
    }
}

export class CallError extends Error {
    constructor(
        public method: string,
        public code: number,
        public errMessage: string,
        public data?: unknown,
    ) {
        const message = `${method} ${code}: ${errMessage}`;
        super(message, {});
    }
}
