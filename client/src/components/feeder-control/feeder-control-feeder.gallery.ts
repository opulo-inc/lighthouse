/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { photonStore } from "@glimmer/stores/photon";
import "./feeder-control-feeder";

// TODO: This doesn't work anymore
export default {
    "no selection": {
        setup() {
            photonStore.set({ selectedAddr: null });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    "not present": {
        setup() {
            photonStore.set({
                selectedAddr: 42,
                feeders: {
                    42: {
                        address: 42,
                        uuid: null,
                        protocol_version: null,
                        present: false,
                        initialized: false,
                        feeding: false,
                        distance_fed: 0,
                    },
                },
            });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    present: {
        setup() {
            photonStore.set({
                selectedAddr: 42,
                feeders: {
                    42: {
                        address: 42,
                        uuid: "ABCDEFABCDEFABCDEF",
                        protocol_version: 1,
                        present: true,
                        initialized: false,
                        feeding: false,
                        distance_fed: 0,
                    },
                },
            });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    ready: {
        setup() {
            photonStore.set({
                selectedAddr: 42,
                feeders: {
                    42: {
                        address: 42,
                        uuid: "ABCDEFABCDEFABCDEF",
                        protocol_version: 1,
                        present: true,
                        initialized: true,
                        feeding: false,
                        distance_fed: 0,
                    },
                },
            });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    feeding: {
        setup() {
            photonStore.set({
                selectedAddr: 42,
                feeders: {
                    42: {
                        address: 42,
                        uuid: "ABCDEFABCDEFABCDEF",
                        protocol_version: 1,
                        present: true,
                        initialized: true,
                        feeding: true,
                        distance_fed: 16,
                    },
                },
            });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
} satisfies GalleryEntries;
