/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { setByPath } from "@glimmer/base/object";
import { makeExampleState } from "@glimmer/core";
import type { GalleryEntries } from "../element-gallery";
import "./machine-control-pneumatics";

export default {
    example: {
        setup({ glimmer, stub, notify }) {
            stub("machine.enable_pump", () => {
                return {};
            });
            stub("machine.disable_pump", () => {
                return {};
            });
            stub("machine.enable_valve", () => {
                return {};
            });
            stub("machine.disable_valve", () => {
                return {};
            });
            stub<Record<string, string>>("machine.pressure", ({ which }) => {
                const newState = glimmer.state.copy().machine;
                setByPath(newState, `controller.pressures.${which}`, Math.round(Math.random() * 5000));
                notify({
                    method: "event.machine.state",
                    params: [newState],
                });
                return {};
            });
            glimmer.state = makeExampleState();
        },
        render() {
            return html`<gl-machine-control-pneumatics></gl-machine-control-pneumatics>`;
        },
    },
} satisfies GalleryEntries;
