/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { setByPath } from "@glimmer/base/object";
import { makeExampleState } from "@glimmer/core";
import type { GalleryEntries } from "../element-gallery";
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
