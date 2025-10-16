/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import _exampleData from "./example-data.json";
import "./flight";
import { store, type Flight } from "./store";

const exampleData = _exampleData as unknown as Flight;

export default {
    initial: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleData);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    "not started": {
        setup() {
            store.set(store.getInitial());
            const data: Flight = {
                ...structuredClone(exampleData),
                state: "paused",
                paused_reason: "step",
                current_placement_name: "C1",
            };
            data.boards[data.current_board_name!]!.placements[data.current_placement_name!]!.state = "initial";
            store.set(data);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    stopped: {
        setup() {
            store.set(store.getInitial());
            store.set({
                ...exampleData,
                state: "stopped",
                current_board_name: null,
                current_placement_name: null,
            });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    completed: {
        setup() {
            store.set(store.getInitial());
            store.set({
                ...exampleData,
                state: "completed",
                current_board_name: null,
                current_placement_name: null,
            });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    running: {
        setup() {
            store.set(store.getInitial());
            const data: Flight = {
                ...structuredClone(exampleData),
                state: "running",
                paused_reason: null,
            };
            data.boards[data.current_board_name!]!.placements[data.current_placement_name!]!.state = "aligning";
            store.set({ ...data, busy: true });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    paused: {
        setup() {
            store.set(store.getInitial());
            store.set(exampleData);
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    "review feed": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleData, review: "feed" });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    "review pick": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleData, review: "pick" });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
    "review align": {
        setup() {
            store.set(store.getInitial());
            store.set({ ...exampleData, review: "align" });
        },
        render() {
            return html`<df-flight></df-flight>`;
        },
    },
} satisfies GalleryEntries;
