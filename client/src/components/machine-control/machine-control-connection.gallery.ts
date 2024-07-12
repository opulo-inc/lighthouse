/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { machineStore, type MachineState } from "@glimmer/stores/machine";
import "./machine-control-connection";

export default {
    "not connected": {
        setup({ stub, notify }) {
            machineStore.set({ connected: false, port: null, error: null });

            stub<Record<string, string>>("machine.connect", ({ port }) => {
                const newState: MachineState = { ...machineStore.get() };
                newState.port = port || "/dev/example";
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
            machineStore.set({
                connected: false,
                port: "/dev/example",
                error: null,
            });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    error: {
        setup({ glimmer }) {
            machineStore.set({
                connected: false,
                port: "/dev/example",
                error: "Example error",
            });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
} satisfies GalleryEntries;
