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
        setup({ stub }) {
            stub("settings.save_and_apply", async (req) => {
                console.log("Stub called with request:", req);
                await wait(2000);
                return { result: (req.params as { settings: SimplifiedSettings }).settings };
            });
        },
        render() {
            return html`<gl-settings></gl-settings>`;
        },
    },
    error: {
        setup({ stub }) {
            stub("settings.save_and_apply", async (req) => {
                await wait(2000);
                return { error: { code: -1, message: "Example error" } };
            });
        },
        render() {
            return html`<gl-settings></gl-settings>`;
        },
    },
} satisfies GalleryEntries;
