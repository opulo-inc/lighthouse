/*
 * Copyright (c) 2023 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { JSONRPC } from "./jsonrpc.js";
import { $, $$, $log, relativeWebSocketURL } from "./helpers.js";

let rpcConnection;

(async function main() {
    $log("Connecting...");

    rpcConnection = new JSONRPC(relativeWebSocketURL("/websocket"), $log);
    await rpcConnection.ready;

    await rpcConnection.call("glimmer.hello");

    wireUpMachineControls();
})();

function wireUpMachineControls() {
    const form = $("#machine-control");
    const connectBtn = form.querySelector(`[name="connect"]`);

    form.addEventListener("submit", (e) => {
        e.preventDefault();
    });

    wireUpButton(form, "connect", async (btn, data) => {
        btn.disabled = true;
        await rpcConnection.call("machine.connect", [data["port"]]);
        btn.variant = "success";
        btn.innerText = "Connected";
    });

    wireUpButton(form, "report-location", async () => {
        await rpcConnection.call("machine.report_position", []);
    });
}

function getFormData(form) {
    const formdata = new FormData(form);
    return Object.fromEntries(formdata.entries());
}

function wireUpButton(form, name, callback) {
    const btn = form.querySelector(`[name="${name}"]`);
    btn.addEventListener("click", async () => {
        const data = getFormData(form);
        btn.loading = true;

        try {
            await callback(btn, data);
            btn.loading = false;
        } catch (e) {
            btn.disabled = false;
            btn.loading = false;
        }
    });
}
