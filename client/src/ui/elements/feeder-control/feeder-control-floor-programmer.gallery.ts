/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { makeExampleState, photonStore } from "@glimmer/core/photon";
import type { GalleryEntries } from "../element-gallery";
import "./feeder-control-floor-programmer";

export default {
    default: {
        setup({ stub }) {
            stub("photon.find_uninitialized", () => {
                return { result: "MOCKED_UUID" };
            });
            stub<[string, number]>("photon.program_floor_address", ([uuid, addr]) => {
                console.log("called with", uuid, addr);

                if (addr == 42) {
                    return { error: { code: -1, message: "no reply" } };
                }

                return {};
            });

            photonStore.state = makeExampleState();
        },
        render() {
            return html`
                <gl-feeder-control-floor-programmer></gl-feeder-control-floor-programmer>
                <p>Use address 42 to simulate an error, other addresses will program successfully</p>
            `;
        },
    },
} satisfies GalleryEntries;
