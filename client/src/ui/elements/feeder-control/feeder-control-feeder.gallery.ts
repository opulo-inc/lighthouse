/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./feeder-control-feeder";

export default {
    "no selection": {
        render() {
            return html`<gl-feeder-control-feeder></gl-feeder-control-feeder>`;
        },
    },
    "not present": {
        render() {
            const feeder = {
                address: 42,
                present: false,
                initialized: false,
                feeding: false,
                distance_fed: 0,
            };
            return html`<gl-feeder-control-feeder .feeder=${feeder}></gl-feeder-control-feeder>`;
        },
    },
    present: {
        render() {
            const feeder = {
                address: 42,
                present: true,
                uuid: "ABCDEFABCDEFABCDEF",
                protocol_version: 1,
                initialized: false,
                feeding: false,
                distance_fed: 0,
            };
            return html`<gl-feeder-control-feeder .feeder=${feeder}></gl-feeder-control-feeder>`;
        },
    },
    ready: {
        render() {
            const feeder = {
                address: 42,
                present: true,
                uuid: "ABCDEFABCDEFABCDEF",
                protocol_version: 1,
                initialized: true,
                feeding: false,
                distance_fed: 0,
            };
            return html`<gl-feeder-control-feeder .feeder=${feeder}></gl-feeder-control-feeder>`;
        },
    },
    feeding: {
        render() {
            const feeder = {
                address: 42,
                present: true,
                uuid: "ABCDEFABCDEFABCDEF",
                protocol_version: 1,
                initialized: true,
                feeding: true,
                distance_fed: 0,
            };
            return html`<gl-feeder-control-feeder .feeder=${feeder}></gl-feeder-control-feeder>`;
        },
    },
} satisfies GalleryEntries;
