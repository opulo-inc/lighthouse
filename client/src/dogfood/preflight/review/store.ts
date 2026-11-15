/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { create } from "@glimmer/rpc/controller";

import type { Flow, View, ViewableItem } from "./schema";
export type { Flow, View, ViewableItem };

const { store, mutate, isBusy } = create<Flow>("preflight.review", {
    state: "initial",
    outcome: "not_done",
    item: null,
    view: null,
    position: null,
});

export { isBusy, store };

export const actions = {
    async start() {
        return await mutate("start");
    },
    async stopViewing() {
        return await mutate("stop_viewing");
    },
    async viewItem(item: ViewableItem, view: View) {
        return await mutate("view_item", { item, view });
    },
    async confirm() {
        return await mutate("confirm");
    },
};
