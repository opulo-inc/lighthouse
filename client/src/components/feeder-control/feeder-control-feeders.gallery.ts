/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { wait } from "@glimmer/common/async";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { makeExampleState, photonioStore } from "@glimmer/stores/photonio";
import "./feeder-control-feeders";

export default {
    default: {
        setup({ stub }) {
            stub("photonio.scan", async () => {
                await wait(2000);
                return {};
            });
            photonioStore.set(makeExampleState());
        },
        render() {
            return html`<gl-feeder-control-feeders></gl-feeder-control-feeders>`;
        },
    },
} satisfies GalleryEntries;
