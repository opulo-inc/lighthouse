/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { setByPath } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { makeExampleState, motionStore, type MotionState } from "@glimmer/stores/motion";
import "./machine-control-pneumatics";

export default {
    example: {
        setup({ stub, notify }) {
            motionStore.set(makeExampleState());

            stub("motion.enable_pump", (args) => {
                console.log("enable_pump", args);
                return {};
            });
            stub("motion.disable_pump", (args) => {
                console.log("disable_pump", args);
                return {};
            });
            stub("motion.enable_valve", (args) => {
                console.log("enable_valve", args);
                return {};
            });
            stub("motion.disable_valve", (args) => {
                console.log("disable_valve", args);
                return {};
            });
            stub<Record<string, string>>("motion.read_pressure", ({ which }) => {
                const newState: MotionState = { ...motionStore.get() };
                setByPath(newState, `controller.pressures.${which}`, Math.round(Math.random() * 5000));
                notify({
                    method: "motion.on_state_changed",
                    params: [newState],
                });
                return {};
            });
        },
        render() {
            return html`<gl-machine-control-pneumatics></gl-machine-control-pneumatics>`;
        },
    },
} satisfies GalleryEntries;
