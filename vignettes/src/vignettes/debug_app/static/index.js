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
    wireUpFeederControls();
    wireUpTestControls();
})();

function wireUpMachineControls() {
    const form = $("#machine-control");

    form.addEventListener("submit", (e) => {
        e.preventDefault();
    });

    wireUpButton(form, "connect", "output", async (btn, data) => {
        btn.disabled = true;
        const result = await rpcConnection.call("machine.connect", [
            data["port"],
        ]);
        btn.variant = "success";
        btn.innerText = "Connected";
        return result;
    });

    wireUpButton(form, "firmware-info", "output", async () => {
        return await rpcConnection.call("machine.firmware_info", []);
    });
    wireUpButton(form, "report-location", "output", async () => {
        return await rpcConnection.call("machine.report_position", []);
    });
    wireUpButton(form, "home-x", "output", async () => {
        return await rpcConnection.call("machine.home_axes", { x: true });
    });
    wireUpButton(form, "home-y", "output", async () => {
        return await rpcConnection.call("machine.home_axes", { y: true });
    });
    wireUpButton(form, "home-z", "output", async () => {
        return await rpcConnection.call("machine.home_axes", { z: true });
    });
    wireUpButton(form, "jog-min", "output", async () => {
        return await rpcConnection.call("machine.move_axes", { x: 10, y: 10 });
    });
    wireUpButton(form, "jog-max", "output", async () => {
        return await rpcConnection.call("machine.move_axes", {
            x: 100,
            y: 100,
        });
    });
    wireUpButton(form, "rotate-left-nozzle", "output", async () => {
        return await rpcConnection.call("machine.move_axes", {
            a: 360,
            relative: true,
        });
    });
    wireUpButton(form, "rotate-right-nozzle", "output", async () => {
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

function wireUpFeederControls() {
    const form = $("#feeder-controls");
    const feederSelect = form.querySelector(`[name="feeder"]`);

    form.addEventListener("submit", (e) => {
        e.preventDefault();
    });

    let feeders;

    wireUpButton(form, "scan", "feeder-output", async (btn, data) => {
        feeders = await rpcConnection.call("photon.scan", []);

        feederSelect.innerHTML = "";
        for (const [addr, uuid] of Object.entries(feeders)) {
            const option = document.createElement("sl-option");
            option.value = addr;
            option.innerText = `${addr}: ${uuid}`;
            feederSelect.appendChild(option);
            console.log(option);
            if (!feederSelect.value) {
                feederSelect.value = addr;
            }
        }

        return `Found ${Array.from(Object.keys(feeders)).length}`;
    });

    wireUpButton(form, "get-uuid", "feeder-output", async (btn, data) => {
        const addr = parseInt(data["feeder"], 10);
        return await rpcConnection.call("photon.get_uuid", [addr]);
    });

    wireUpButton(form, "initialize", "feeder-output", async (btn, data) => {
        const addr = parseInt(data["feeder"], 10);
        return await rpcConnection.call("photon.initialize", [
            addr,
            feeders[addr],
        ]);
    });

    wireUpButton(form, "get-version", "feeder-output", async (btn, data) => {
        const addr = parseInt(data["feeder"], 10);
        return await rpcConnection.call("photon.get_protocol_version", [addr]);
    });

    wireUpButton(form, "feed", "feeder-output", async (btn, data) => {
        const addr = parseInt(data["feeder"], 10);
        let distance = parseInt(data["distance"], 10);
        if (data["direction"] == "back") {
            distance *= -1;
        }
        return await rpcConnection.call("photon.feed", [addr, distance]);
    });

    wireUpButton(form, "identify", "broadcast-output", async (btn, data) => {
        const uuid = data["uuid"];
        return await rpcConnection.call("photon.identify", [uuid]);
    });

    wireUpButton(form, "get-address", "broadcast-output", async (btn, data) => {
        const uuid = data["uuid"];
        return await rpcConnection.call("photon.get_address", [uuid]);
    });

    wireUpButton(
        form,
        "find-uninitialized",
        "broadcast-output",
        async (btn, data) => {
            return await rpcConnection.call("photon.find_uninitialized", []);
        }
    );

    wireUpButton(
        form,
        "program-floor-address",
        "broadcast-output",
        async (btn, data) => {
            const uuid = data["uuid"];
            const addr = parseInt(data["floor-address"], 10);
            return await rpcConnection.call("photon.program_floor_address", [
                uuid,
                addr,
            ]);
        }
    );
}

function wireUpTestControls() {
    const form = $("#tests");

    form.addEventListener("submit", (e) => {
        e.preventDefault();
    });

    wireUpButton(form, "test-tmc", "output", async (btn, data) => {
        return await rpcConnection.call("machine.tmc_info", []);
    });

    wireUpButton(form, "test-vacuum", "output", async (btn, data) => {
        const l_value = await rpcConnection.call("machine.read_vacuum", [0]);
        const r_value = await rpcConnection.call("machine.read_vacuum", [1]);

        return (
            `Left: ${l_value.toFixed(2)} kPa\n` +
            `Right: ${r_value.toFixed(2)} kPa`
        );
    });
}

function getFormData(form) {
    const formdata = new FormData(form);
    return Object.fromEntries(formdata.entries());
}

function wireUpButton(form, name, output_name, callback) {
    const btn = form.querySelector(`[name="${name}"]`);
    const output = form.querySelector(`[name="${output_name}"]`);
    btn.addEventListener("click", async () => {
        const data = getFormData(form);
        btn.loading = true;

        try {
            const result = await callback(btn, data);
            output.value = result;
            btn.loading = false;
        } catch (e) {
            console.log(e);
            output.value = e.message;
            btn.disabled = false;
            btn.loading = false;
        }
    });
}

function wireUpToggle(form, name, rpc_methods, rpc_args) {
    wireUpButton(form, name, "output", async (btn, data) => {
        const method = data[name] === "1" ? rpc_methods[1] : rpc_methods[0];
        return await rpcConnection.call(method, rpc_args);
    });
}
