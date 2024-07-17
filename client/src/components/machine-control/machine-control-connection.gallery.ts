/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { motionStore, type MotionState } from "@glimmer/stores/motion";
import "./machine-control-connection";

export default {
    "not connected": {
        setup({ stub, notify }) {
            motionStore.set({ ready: false, error: null });

            stub<Record<string, string>>("machine.connect", ({ port }) => {
                const newState: MotionState = { ...motionStore.get() };
                // newState.port = port || "/dev/example";
                newState.ready = true;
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
            motionStore.set({
                ready: false,
                // port: "/dev/example",
                error: null,
            });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
    error: {
        setup() {
            motionStore.set({
                ready: false,
                // port: "/dev/example",
                error: "Example error",
            });
        },
        render() {
            return html`<gl-machine-control-connection></gl-machine-control-connection>`;
        },
    },
} satisfies GalleryEntries;
