/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import { setByPath } from "../../../base/object";
import { makeExampleState } from "../../../core/state";
import type { GalleryEntries } from "../element-gallery/types";
import "./machine-control-axes";

export default {
    example: {
        setup({ glimmer, stub, notify }) {
            stub("machine.move", () => {
                return {};
            });
            stub("machine.home", (axes: Record<string, true>) => {
                const newState = glimmer.state.copy().machine;

                for (const [axis] of Object.keys(axes)) {
                    setByPath(newState, `controller.axes.${axis}.position`, "0");
                }

                notify({
                    method: "event.machine.state",
                    params: [newState],
                });

                return {};
            });
            glimmer.state = makeExampleState();
        },
        render() {
            return html`<gl-machine-control-axes></gl-machine-control-axes>`;
        },
    },
} satisfies GalleryEntries;
