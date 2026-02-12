/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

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

export class TransportError extends Error {}
