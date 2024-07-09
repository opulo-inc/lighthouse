/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { setByPath } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { machineStore, makeExampleState, type MachineState } from "@glimmer/stores/machine";
import "./machine-control-lights";

export default {
    example: {
        setup({ stub, notify }) {
            machineStore.set(makeExampleState());

            stub<{ which: string; color: [number, number, number, number] }>(
                "machine.set_light",
                ({ which, color }) => {
                    const newState: MachineState = { ...machineStore.get() };
                    setByPath(newState, `controller.lights.${which}`, color);
                    notify({
                        method: "event.machine.state",
                        params: [newState],
                    });
                    console.log(which, color);
                    return {};
                },
            );
        },
        render() {
            return html`<gl-machine-control-lights></gl-machine-control-lights>`;
        },
    },
} satisfies GalleryEntries;
