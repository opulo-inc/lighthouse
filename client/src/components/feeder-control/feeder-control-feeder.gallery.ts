/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { photonioStore } from "@glimmer/stores/photonio";
import "./feeder-control-feeder";

export default {
    "no selection": {
        setup() {
            photonioStore.set({ selectedAddr: null });
        },
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    "not present": {
        setup() {
            photonioStore.set({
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
            photonioStore.set({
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
            photonioStore.set({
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
            photonioStore.set({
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
