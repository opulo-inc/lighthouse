/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { setByPath } from "@glimmer/base/object";
import { machineStore, makeExampleState } from "@glimmer/core/machine";
import type { GalleryEntries } from "../element-gallery";
import "./machine-control-lights";

export default {
    example: {
        setup({ stub, notify }) {
            stub<{ which: string; brightness: number; color: [number, number, number] }>(
                "machine.set_light",
                ({ which, brightness, color }) => {
                    const newState = { ...machineStore.state };
                    setByPath(newState, `controller.lights.${which}`, {
                        brightness,
                        color,
                    });
                    notify({
                        method: "event.machine.state",
                        params: [newState],
                    });
                    return {};
                },
            );

            machineStore.state = makeExampleState();
        },
        render() {
            return html`<gl-machine-control-lights></gl-machine-control-lights>`;
        },
    },
} satisfies GalleryEntries;
