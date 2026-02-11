/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import type { GlSlider } from "@glimmer/elements";
import type { GalleryContext, GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";

import "./flight";

import autonomousAllFailExamples from "glob:./example-data/autonomous_all_fail/*.json";
import autonomousAllOkExamples from "glob:./example-data/autonomous_all_ok/*.json";
import takeoverAlignAndRetryFeedExamples from "glob:./example-data/takeover_align_and_retry_feed/*.json";
import oneStepExample from "./example-data/advance.json";
import cancelledPlacementExample from "./example-data/cancel_placement.json";
import pausedOnFailExample from "./example-data/paused_on_fail.json";
import skippedPlacementExample from "./example-data/skip_placement.json";
import takeoverAlignErrExample from "./example-data/takeover_align_err.json";
import takeoverAlignOkAdjustedExample from "./example-data/takeover_align_ok+adjusted.json";
import takeoverAlignOkExample from "./example-data/takeover_align_ok.json";
import takeoverFeedErrExample from "./example-data/takeover_feed_err.json";
import takeoverFeedOkExample from "./example-data/takeover_feed_ok.json";
import takeoverPickErrExample from "./example-data/takeover_pick_err.json";
import takeoverPickOkExample from "./example-data/takeover_pick_ok.json";

import type { Flight } from "./schema";
import { store } from "./store";

let timelineKeys: string[] = [];
let timelineKey: string | null | undefined = null;

const timelineEntries = mapValues(
    {
        "autonomous all ok": autonomousAllOkExamples,
        "autonomous all fail": autonomousAllFailExamples,
        "takeover align and retry feed": takeoverAlignAndRetryFeedExamples,
    },
    (timeline) => ({
        setup() {
            timelineKeys = Array.from(Object.keys(timeline));
            timelineKey = timelineKeys[0];
            console.log({ timelineKeys });
        },
        render({ host }: GalleryContext) {
            const _handleSlider = (e: InputEvent) => {
                const slider = e.target as GlSlider;
                const index = slider.value;
                timelineKey = timelineKeys[index];
                host.requestUpdate();
            };

            const data = timeline[timelineKey ?? ""];

            store.set(store.getInitial());
            store.set(data as unknown as Flight);

            return html`<gl-stack style="width: 100%; height: 100%; overflow: hidden;">
                <gl-slider min="0" max=${timelineKeys.length - 1} step="1" @input=${_handleSlider}></gl-slider>
                <output>${timelineKey}</output>
                <df-flight></df-flight>
            </gl-stack>`;
        },
    }),
);

export default {
    "one step": {
        setup() {
            store.set(store.getInitial());
            store.set(oneStepExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "with pause points": {
        setup() {
            store.set(store.getInitial());
            store.set({
                ...(oneStepExample as unknown as Flight),
                pause_points: [
                    {
                        board: "ring-light",
                        placement: "R1",
                        type: "fed",
                        part: null,
                    },
                    {
                        board: "ring-light",
                        placement: "U1",
                        type: "picked",
                        part: null,
                    },
                ],
            });
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "paused on error": {
        setup() {
            store.set(store.getInitial());
            store.set(pausedOnFailExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "skipped one": {
        setup() {
            store.set(store.getInitial());
            store.set(skippedPlacementExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "cancelled one": {
        setup() {
            store.set(store.getInitial());
            store.set(cancelledPlacementExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover feed ok": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverFeedOkExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover feed err": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverFeedErrExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover pick ok": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverPickOkExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover pick err": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverPickErrExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover align ok": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverAlignOkExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover align ok adjusted": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverAlignOkAdjustedExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    "takeover align err": {
        setup() {
            store.set(store.getInitial());
            store.set(takeoverAlignErrExample as unknown as Flight);
        },
        render({ host }: GalleryContext) {
            return html`<df-flight></df-flight>`;
        },
    },
    ...timelineEntries,
} satisfies GalleryEntries;
