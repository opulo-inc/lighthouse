/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./check-secondary-nozzle";
import { store } from "./store";

export default {
    initial: {
        setup() {
            store.set({ ...store.getInitial(), state: "initial" });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    },
    measuring: {
        setup() {
            store.set({ ...store.getInitial(), state: "measuring" });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    },
    measured: {
        setup() {
            store.set({ ...store.getInitial(), state: "measured" });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    },
    pending: {
        setup() {
            store.set({ ...store.getInitial(), state: "pending" });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    },
    pendingError: {
        setup() {
            store.set({
                ...store.getInitial(),
                state: "pending",
                result: {
                    error: {
                        message: "Example error",
                        image: null,
                        error: {
                            type: "ExampleError",
                            str: "ExampleError: example message",
                            repr: "<repr>",
                            module: "example",
                        },
                    },
                },
            });
        },
        render() {
            return html`<df-check-secondary-nozzle></df-check-secondary-nozzle>`;
        },
    },
} satisfies GalleryEntries;

export const name = "check-visual-home";
