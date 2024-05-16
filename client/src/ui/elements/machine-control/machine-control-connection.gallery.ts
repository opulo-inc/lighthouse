/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { machineStore } from "@glimmer/core";
import type { GalleryEntries } from "../element-gallery";
import "./machine-control-connection";

export default {
    "not connected": {
        setup({ stub, notify }) {
            machineStore.state = {
                connected: false,
            };

            stub<Record<string, string>>("machine.connect", ({ port }) => {
                const newState = { ...machineStore.state };
                newState.port == port || "/dev/example";
                newState.connected = true;
                notify({
                    method: "event.machine.state",
                    params: [newState],
                });
                return {};
            });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    connected: {
        setup() {
            machineStore.state = {
                connected: true,
                port: "/dev/example",
                controller: {
                    axes: {},
                    firmware_info: "Example firmware",
                    debug_info: "",
                    movement_enabled: true,
                    pumps: {},
                    valves: {},
                    lights: {},
                    pressures: {},
                },
                error: undefined,
            };
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    error: {
        setup({ glimmer }) {
            machineStore.state = {
                connected: false,
                port: "/dev/example",
                error: "Example error",
            };
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
} satisfies GalleryEntries;
