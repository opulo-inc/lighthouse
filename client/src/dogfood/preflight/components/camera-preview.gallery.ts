/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./camera-preview";

export default {
    basic: {
        setup() {},
        render() {
            return html`<df-camera-preview show-top show-bottom show-vision></df-camera-preview>`;
        },
    },
    message: {
        render() {
            return html`<df-camera-preview show-top>
                <gl-message variant="danger" slot="message">Hello, I am a message!</gl-message>
            </df-camera-preview>`;
        },
    },
    topVision: {
        setup() {},
        render() {
            return html`<df-camera-preview show-top show-vision></df-camera-preview>`;
        },
    },
    topOnly: {
        setup() {},
        render() {
            return html`<df-camera-preview show-top></df-camera-preview>`;
        },
    },
    topVisionSelected: {
        setup() {},
        render() {
            return html`<df-camera-preview show-top show-vision selected="vision"></df-camera-preview>`;
        },
    },
} satisfies GalleryEntries;
