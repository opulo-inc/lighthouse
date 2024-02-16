/*
 * Copyright (c) 2023 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { JSONRPC } from "./jsonrpc.js";
import { $, $$, $log, relativeWebSocketURL } from "./helpers.js";

const ui = {
    connect: $("#connect"),
};

let rpcConnection;

(async function main() {
    $log("Connecting...");

    rpcConnection = new JSONRPC(relativeWebSocketURL("/websocket"), $log);
    await rpcConnection.ready;

    const resp = await rpcConnection.call("hello");
    console.log(resp);

    wireUpCallWidget("call-greet", "greet", "positional");
    wireUpCallWidget("call-format-date", "format_date", "named");
    wireUpCallWidget("call-inspect", "inspect", "structured");
})();

function wireUpCallWidget(containerId, method, argStyle) {
    const container = document.getElementById(containerId);
    const button = container.querySelector("button");
    const form = container.querySelector("form");
    const output = container.querySelector("pre");

    const call = async () => {
        const formdata = new FormData(form);

        let params;
        if (argStyle == "positional") {
            params = Array.from(formdata.values());
        } else if (argStyle == "named") {
            params = Object.fromEntries(
                Array.from(formdata.entries()).filter(([key, val]) => {
                    return val !== "";
                })
            );
        } else {
            params = Object.fromEntries(
                Array.from(formdata.entries()).map(([key, val]) => {
                    return [key, JSON.parse(val)];
                })
            );
        }

        let response;
        try {
            response = await rpcConnection.call(method, params);
            response = JSON.stringify(response);
        } catch (e) {
            response = `Error: ${e.message}`;
        }
        output.innerText = response;
    };

    button.addEventListener("click", () => {
        call();
    });
}
