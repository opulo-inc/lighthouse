/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export { WebSocketConnection as Connection } from "./connection";
export { ConnectionStub, type StubCallback } from "./connection-stub";
export { CallError, ConnectionError } from "./errors";
export { type ConnectionState, type IConnection, type Request, type RequestParams, type Response } from "./types";
