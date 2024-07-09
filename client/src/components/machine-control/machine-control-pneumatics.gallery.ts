/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { setByPath } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { machineStore, makeExampleState, type MachineState } from "@glimmer/stores/machine";
import "./machine-control-pneumatics";

export default {
    example: {
        setup({ stub, notify }) {
            machineStore.set(makeExampleState());

            stub("machine.enable_pump", (args) => {
                console.log("enable_pump", args);
                return {};
            });
            stub("machine.disable_pump", (args) => {
                console.log("disable_pump", args);
                return {};
            });
            stub("machine.enable_valve", (args) => {
                console.log("enable_valve", args);
                return {};
            });
            stub("machine.disable_valve", (args) => {
                console.log("disable_valve", args);
                return {};
            });
            stub<Record<string, string>>("machine.pressure", ({ which }) => {
                const newState: MachineState = { ...machineStore.get() };
                setByPath(newState, `controller.pressures.${which}`, Math.round(Math.random() * 5000));
                notify({
                    method: "event.machine.state",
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
