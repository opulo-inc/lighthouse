/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { makeExampleState, photonioStore } from "@glimmer/stores/photonio";
import "./feeder-control-floor-programmer";

export default {
    default: {
        setup({ stub }) {
            stub("photonio.find_uninitialized", () => {
                return { result: "MOCKED_UUID" };
            });
            stub<[string, number]>("photonio.program_floor_address", ([uuid, addr]) => {
                console.log("called with", uuid, addr);

                if (addr == 42) {
                    return { error: { code: -1, message: "no reply" } };
                }

                return {};
            });

            photonioStore.set(makeExampleState());
        },
        render() {
            return html`
                <gl-feeder-control-floor-programmer></gl-feeder-control-floor-programmer>
                <p>Use address 42 to simulate an error, other addresses will program successfully</p>
            `;
        },
    },
} satisfies GalleryEntries;
