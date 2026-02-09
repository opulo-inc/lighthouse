/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./cameras";

export default {
    basic: {
        setup() {},
        render() {
            return html`<df-cameras show-top show-bottom show-vision></df-cameras>`;
        },
    },
    message: {
        render() {
            return html`<df-cameras show-top>
                <gl-message variant="danger" slot="message">Hello, I am a message!</gl-message>
            </df-cameras>`;
        },
    },
    resultOk: {
        render() {
            const result = {
                value: {
                    image_url: "/static/images/color-bars-eye.svg",
                },
            };
            return html`<df-cameras show-vision .visionResult=${result}></df-cameras>`;
        },
    },
    resultErr: {
        render() {
            const result = {
                error: {
                    image_url: "/static/images/color-bars-eye.svg",
                },
            };
            return html`<df-cameras show-vision .visionResult=${result}></df-cameras>`;
        },
    },
    topVision: {
        setup() {},
        render() {
            return html`<df-cameras show-top show-vision></df-cameras>`;
        },
    },
    topOnly: {
        setup() {},
        render() {
            return html`<df-cameras show-top></df-cameras>`;
        },
    },
    topVisionSelected: {
        setup() {},
        render() {
            return html`<df-cameras show-top show-vision selected="vision"></df-cameras>`;
        },
    },
} satisfies GalleryEntries;
