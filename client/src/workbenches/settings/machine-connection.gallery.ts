/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { machineioStore } from "@glimmer/stores/machineio";
import { motionStore } from "@glimmer/stores/motion";

import "./machine-connection";

export default {
    "not connected": {
        setup({ stub, notify }) {
            machineioStore.set({ connected: false, error: null, port: null });
            motionStore.set({ ready: false });

            stub<Record<string, string>>("machineio.connect", ({ port }) => {
                notify({
                    method: "machineio.on_state_changed",
                    params: [{ connected: true, error: null, port: port || "" }],
                });
                notify({
                    method: "motion.on_state_changed",
                    params: [{ ...motionStore.get(), ready: true }],
                });
                return {};
            });
        },
        render() {
            return html`<gl-settings-workbench-machine-connection></gl-settings-workbench-machine-connection>`;
        },
    },
    connected: {
        setup() {
            machineioStore.set({ connected: true, error: null, port: "/dev/example" });
            motionStore.set({
                ready: true,
                controller: { ...motionStore.get().controller!, firmware_info: "Example firmware info" },
            });
        },
        render() {
            return html`<gl-settings-workbench-machine-connection></gl-settings-workbench-machine-connection>`;
        },
    },
    error: {
        setup() {
            machineioStore.set({ connected: false, error: "Example error", port: "/dev/example" });
            motionStore.set({ ready: false });
        },
        render() {
            return html`<gl-settings-workbench-machine-connection></gl-settings-workbench-machine-connection>`;
        },
    },
} satisfies GalleryEntries;
