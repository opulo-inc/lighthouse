/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export class JSONRPC {
    constructor(url, log = console.log) {
        this.log = log;
        this._idCount = 0;
        this._calls = new Map();

        this.ready = new Promise((resolve, reject) => {
            this._ready = { resolve: resolve, reject: reject };
        });

        this.ws = new WebSocket(url);
        this.ws.addEventListener("open", () => this._on_connect());
        this.ws.addEventListener("close", (event) =>
            this._on_disconnect(event)
        );
        this.ws.addEventListener("message", (msg) => this._on_message(msg));
        this.ws.addEventListener("error", (event) => this._on_error(event));
    }

    call(method, params) {
        const id = this._nextId();

        return new Promise((resolve, reject) => {
            try {
                this._request(id, method, params);
                this._calls.set(id, { resolve: resolve, reject: reject });
            } catch (e) {
                reject(e);
            }
        });
    }

    _nextId() {
        const id = this._idCount;
        this._idCount += 1;
        return id;
    }

    _request(id, method, params) {
        const body = {
            jsonrpc: "2.0",
            method: method,
            id: id,
            params: params,
        };

        const encoded = JSON.stringify(body);

        this.log("Sending", encoded);
        this.ws.send(encoded);
    }

    _on_connect() {
        this.log(`Connected to ${this.ws.url}`);
        this._ready.resolve();
    }

    _on_error(err) {
        this.log(`Connection error:`, err);
        this._ready.reject(err);
    }

    _on_disconnect() {
        this.log("Connection closed");
    }

    _on_message(msg) {
        this.log(
            "Received",
            msg.data.length > 80 ? msg.data.slice(0, 67) + "..." : msg.data
        );
        const response = JSON.parse(msg.data);
        const id = response["id"];

        if (id === null || id === undefined) {
            this.log(`Unknown notification: ${response["method"]}`);
            return;
        }

        const promise = this._calls.get(id);

        if (!promise) {
            this.log(`No request found for response ${id}`);
            return;
        }

        if (!response["error"]) {
            promise.resolve(response["result"]);
        } else {
            promise.reject(response["error"]);
        }

        this._calls.delete(key);
    }
}
