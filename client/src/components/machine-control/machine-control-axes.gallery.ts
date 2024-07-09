/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { setByPath } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { machineStore, makeExampleState, type MachineState } from "@glimmer/stores/machine";
import "./machine-control-axes";

export default {
    example: {
        setup({ stub, notify }) {
            const modify = (fn: (state: MachineState) => MachineState) => {
                let newState: MachineState = { ...machineStore.get() };
                newState = fn(newState);
                notify({
                    method: "event.machine.state",
                    params: [newState],
                });
            };

            stub("machine.move", (axes: Record<string, string>) => {
                console.log(axes);
                modify((state) => {
                    for (const [axis, position] of Object.entries(axes)) {
                        setByPath(state, `controller.axes.${axis}.position`, position);
                    }
                    return state;
                });
            });
            stub("machine.home", (axes: Record<string, true>) => {
                modify((state) => {
                    for (const [axis] of Object.keys(axes)) {
                        setByPath(state, `controller.axes.${axis}.position`, "0");
                    }
                    return state;
                });
            });

            machineStore.set(makeExampleState());
        },
        render() {
            return html`<gl-machine-control-axes></gl-machine-control-axes>`;
        },
    },
} satisfies GalleryEntries;
