/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { setByPath } from "@glimmer/common/object";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { makeExampleState, motionStore, type MotionState } from "@glimmer/stores/motion";
import "./machine-control-axes";

export default {
    example: {
        setup({ stub, notify }) {
            const modify = (fn: (state: MotionState) => MotionState) => {
                let newState: MotionState = { ...motionStore.get() };
                newState = fn(newState);
                notify({
                    method: "motion.on_state_changed",
                    params: [newState],
                });
            };

            stub("motion.move", (axes: Record<string, string>) => {
                console.log(axes);
                modify((state) => {
                    for (const [axis, position] of Object.entries(axes)) {
                        setByPath(state, `controller.axes.${axis}.position`, position);
                    }
                    return state;
                });
            });
            stub("motion.home", (axes: Record<string, true>) => {
                modify((state) => {
                    for (const [axis] of Object.keys(axes)) {
                        setByPath(state, `controller.axes.${axis}.position`, "0");
                    }
                    return state;
                });
            });

            motionStore.set(makeExampleState());
        },
        render() {
            return html`<gl-machine-control-axes></gl-machine-control-axes>`;
        },
    },
} satisfies GalleryEntries;
