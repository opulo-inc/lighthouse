/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { wait } from "@glimmer/common/async";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./settings";
import type { SimplifiedSettings } from "./store";

export default {
    default: {
        setup({ stub, notify }) {
            stub("settings.save_and_apply", async (req) => {
                console.log("Stub called with request:", req);
                const settings = (req.params as { settings: SimplifiedSettings }).settings;
                await wait(2000);
                notify({
                    name: "settings.changed",
                    value: { settings, apply_result: { value: "ok" } },
                    ts: 1,
                });
                return;
            });
        },
        render() {
            return html`<df-settings></df-settings>`;
        },
    },
    error: {
        setup({ stub, notify }) {
            stub("settings.save_and_apply", async (req) => {
                console.log("Stub called with request:", req);
                const settings = (req.params as { settings: SimplifiedSettings }).settings;
                await wait(2000);
                notify({
                    name: "settings.changed",
                    value: { settings, apply_result: { error: { error: "error" } } },
                    ts: 1,
                });
                return;
            });
        },
        render() {
            return html`<df-settings></df-settings>`;
        },
    },
} satisfies GalleryEntries;
