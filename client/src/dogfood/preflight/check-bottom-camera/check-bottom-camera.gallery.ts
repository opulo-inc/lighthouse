/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import type { ExceptionInfo } from "@glimmer/dogfood/common/exception-info";
import { identityMatrix } from "@glimmer/dogfood/common/geometry";
import "./check-bottom-camera";
import { store, type CameraCalibration } from "./store";

const exampleCameraCalibration: CameraCalibration = {
    matrix: [...identityMatrix],
    image_size: [1280, 720],
    position: [101, 102],
    pixels_per_mm: 42,
    is_y_flipped: true,
};

const exampleException: ExceptionInfo = {
    type: "ExampleError",
    str: "ExampleError: example message",
    repr: "<repr>",
    module: "example",
};

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial" });
        },
        render() {
            return html`<df-check-bottom-camera></df-check-bottom-camera>`;
        },
    },
    calibrating: {
        setup() {
            store.set({ ...store.getInitial(), state: "calibrating" });
        },
        render() {
            return html`<df-check-bottom-camera></df-check-bottom-camera>`;
        },
    },
    calibrated: {
        setup() {
            store.set({ ...store.getInitial(), state: "calibrated", result: { value: exampleCameraCalibration } });
        },
        render() {
            return html`<df-check-bottom-camera></df-check-bottom-camera>`;
        },
    },
    errored: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "errored",
                result: { error: { message: "Example error", image: null, error: exampleException } },
            });
        },
        render() {
            return html`<df-check-bottom-camera></df-check-bottom-camera>`;
        },
    },
} satisfies GalleryEntries;
