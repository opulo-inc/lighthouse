/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { makeExampleState, photonStore } from "@glimmer/core/photon";
import type { GalleryEntries } from "../element-gallery";
import "./feeder-control-feeders";

export default {
    default: {
        setup() {
            photonStore.state = makeExampleState();
        },
        render() {
            return html`<gl-feeder-control-feeders></gl-feeder-control-feeders>`;
        },
    },
} satisfies GalleryEntries;
