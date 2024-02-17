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
        const result = await rpcConnection.call("machine.connect", [
            data["port"],
        ]);
        btn.variant = "success";
        btn.innerText = "Connected";
        return result;
    });

    wireUpButton(form, "firmware-info", async () => {
        return await rpcConnection.call("machine.firmware_info", []);
    });
    wireUpButton(form, "report-location", async () => {
        return await rpcConnection.call("machine.report_position", []);
    });
    wireUpButton(form, "home-x", async () => {
        return await rpcConnection.call("machine.home_axes", { x: true });
    });
    wireUpButton(form, "home-y", async () => {
        return await rpcConnection.call("machine.home_axes", { y: true });
    });
    wireUpButton(form, "home-z", async () => {
        return await rpcConnection.call("machine.home_axes", { z: true });
    });
    wireUpButton(form, "jog-min", async () => {
        return await rpcConnection.call("machine.move_axes", { x: 10, y: 10 });
    });
    wireUpButton(form, "jog-max", async () => {
        return await rpcConnection.call("machine.move_axes", {
            x: 100,
            y: 100,
        });
    });
    wireUpButton(form, "rotate-left-nozzle", async () => {
        return await rpcConnection.call("machine.move_axes", {
            a: 360,
            relative: true,
        });
    });
    wireUpButton(form, "rotate-right-nozzle", async () => {
        return await rpcConnection.call("machine.move_axes", {
            b: 360,
            relative: true,
        });
    });
    wireUpToggle(
        form,
        "left-air",
        ["machine.disable_air_pump", "machine.enable_air_pump"],
        [0]
    );
    wireUpToggle(
        form,
        "right-air",
        ["machine.disable_air_pump", "machine.enable_air_pump"],
        [1]
    );
    wireUpToggle(
        form,
        "left-vac",
        ["machine.disable_solenoid", "machine.enable_solenoid"],
        [0]
    );
    wireUpToggle(
        form,
        "right-vac",
        ["machine.disable_solenoid", "machine.enable_solenoid"],
        [1]
    );
    wireUpToggle(
        form,
        "ring-lights",
        ["machine.enable_leds", "machine.disable_leds"],
        []
    );
    wireUpToggle(
        form,
        "steppers",
        ["machine.enable_steppers", "machine.disable_steppers"],
        []
    );
}

function getFormData(form) {
    const formdata = new FormData(form);
    return Object.fromEntries(formdata.entries());
}

function wireUpButton(form, name, callback) {
    const btn = form.querySelector(`[name="${name}"]`);
    const output = form.querySelector(`[name="output"]`);
    btn.addEventListener("click", async () => {
        const data = getFormData(form);
        btn.loading = true;

        try {
            const result = await callback(btn, data);
            output.value = result;
            btn.loading = false;
        } catch (e) {
            output.value = e.message;
            btn.disabled = false;
            btn.loading = false;
        }
    });
}

function wireUpToggle(form, name, rpc_methods, rpc_args) {
    wireUpButton(form, name, async (btn, data) => {
        const method = data[name] === "1" ? rpc_methods[1] : rpc_methods[0];
        return await rpcConnection.call(method, rpc_args);
    });
}
