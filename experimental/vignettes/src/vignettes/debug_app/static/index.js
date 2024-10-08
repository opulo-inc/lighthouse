/*
 * Copyright (c) 2023 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    $log,
    $make,
    getFormData,
    relativeWebSocketURL,
    strToInt,
} from "./helpers.js";
import { JSONRPC } from "./jsonrpc.js";

let rpcConnection;

window.addEventListener("load", async function main() {
    /* Immediately connect to the host when the page loads. */
    $log("Connecting...");

    rpcConnection = new JSONRPC(relativeWebSocketURL("/websocket"), $log);
    await rpcConnection.ready;

    await rpcConnection.call("glimmer.hello");

    disableFormDefaultActions();
    wireUpMachineControls();
    wireUpFeederControls();
    wireUpTestControls();
    wireUpGcodeConsole();
});

function disableFormDefaultActions() {
    /* Prevents <form> elements from submitting, since we handle all their stuff in JavaScript */
    for (const form of document.querySelectorAll("form")) {
        form.addEventListener("submit", (e) => {
            e.preventDefault();
        });
    }
}

function wireUpMachineControls() {
    const form = document.querySelector("#machine-control");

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

function wireUpFeederControls() {
    const form = document.querySelector("#feeder-controls");
    const broadcastForm = document.querySelector("#feeder-broadcast-controls");
    const feederSelect = form.querySelector(`[name="feeder"]`);
    let feeders;

    wireUpButton(form, "scan", async (btn, data) => {
        feeders = await rpcConnection.call("photon.scan", []);

        feederSelect.innerHTML = "";
        for (const [addr, uuid] of Object.entries(feeders)) {
            const option = $make("sl-option", {
                value: addr,
                innerText: `${addr}: ${uuid}`,
            });
            feederSelect.appendChild(option);
            if (!feederSelect.value) {
                feederSelect.value = addr;
            }
        }

        return `Found ${Array.from(Object.keys(feeders)).length} feeders`;
    });

    wireUpButton(form, "get-uuid", async (btn, data) => {
        const addr = strToInt(data["feeder"]);
        return await rpcConnection.call("photon.get_uuid", [addr]);
    });

    wireUpButton(form, "initialize", async (btn, data) => {
        const addr = strToInt(data["feeder"]);
        return await rpcConnection.call("photon.initialize", [
            addr,
            feeders[addr],
        ]);
    });

    wireUpButton(form, "get-version", async (btn, data) => {
        const addr = strToInt(data["feeder"]);
        return await rpcConnection.call("photon.get_protocol_version", [addr]);
    });

    wireUpButton(form, "feed", async (btn, data) => {
        const addr = strToInt(data["feeder"]);
        let distance = strToInt(data["distance"]);
        if (data["direction"] == "back") {
            distance *= -1;
        }
        return await rpcConnection.call("photon.feed", [addr, distance]);
    });

    wireUpButton(broadcastForm, "identify", async (btn, data) => {
        const uuid = data["uuid"];
        return await rpcConnection.call("photon.identify", [uuid]);
    });

    wireUpButton(broadcastForm, "get-address", async (btn, data) => {
        const uuid = data["uuid"];
        return await rpcConnection.call("photon.get_address", [uuid]);
    });

    wireUpButton(broadcastForm, "find-uninitialized", async (btn, data) => {
        return await rpcConnection.call("photon.find_uninitialized", []);
    });

    wireUpButton(broadcastForm, "program-floor-address", async (btn, data) => {
        const uuid = data["uuid"];
        const addr = strToInt(data["floor-address"]);
        return await rpcConnection.call("photon.program_floor_address", [
            uuid,
            addr,
        ]);
    });
}

function wireUpTestControls() {
    const form = document.querySelector("#tests");

    wireUpButton(form, "test-tmc", async (btn, data) => {
        return await rpcConnection.call("machine.tmc_info", []);
    });

    wireUpButton(form, "test-vacuum", async (btn, data) => {
        const l_value = await rpcConnection.call("machine.read_vacuum", [0]);
        const r_value = await rpcConnection.call("machine.read_vacuum", [1]);

        return (
            `Left: ${l_value.toFixed(2)} kPa\n` +
            `Right: ${r_value.toFixed(2)} kPa`
        );
    });
}

function wireUpGcodeConsole() {
    const form = document.querySelector("#gcode");
    const output = form.querySelector("#gcode-output");

    wireUpButton(form, "send", async (btn, data) => {
        const cmd = data["gcode"].toUpperCase();
        if (!cmd) {
            return;
        }

        output.textContent += `> ${cmd}\n`;

        const resp = await rpcConnection.call("machine.gcode", [cmd]);

        output.textContent += `${resp}\n`;
    });
}

function wireUpButton(form, name, callback) {
    const btn = form.querySelector(`[name="${name}"]`);
    const output = form.querySelector(`[name="output"]`) || {};
    btn.addEventListener("click", async () => {
        const data = getFormData(form);
        btn.loading = true;
        output.value = "...";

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
    wireUpButton(form, name, async (btn, data) => {
        const method = data[name] === "1" ? rpc_methods[1] : rpc_methods[0];
        return await rpcConnection.call(method, rpc_args);
    });
}
