/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { gcodeioStore } from "@glimmer/stores/gcodeio";
import { motionStore } from "@glimmer/stores/motion";
import "./machine-control-connection";

export default {
    "not connected": {
        setup({ stub, notify }) {
            gcodeioStore.set({ connected: false, error: null, port: null });
            motionStore.set({ ready: false });

            stub<Record<string, string>>("gcodeio.connect", ({ port }) => {
                notify({
                    method: "gcodeio.on_state_changed",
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
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    connected: {
        setup() {
            gcodeioStore.set({ connected: true, error: null, port: "/dev/example" });
            motionStore.set({ ready: true });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    error: {
        setup() {
            gcodeioStore.set({ connected: false, error: "Example error", port: "/dev/example" });
            motionStore.set({ ready: false });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
} satisfies GalleryEntries;
