/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec2, Vec3 } from "@glimmer/dogfood/common/geometry";
import { createHostStore } from "@glimmer/dogfood/stores";

import type { Flight } from "./schema";

const { store, promises, call } = createHostStore<Flight>("flight", {
    runner_state: "initial",
    pause_point: null,
    pause_points: [],
    state: "not_started",
    outcome: null,
    boards: [],
    current_board: null,
    current_board_state: null,
    current_placement: null,
    current_placement_state: null,
    last_action: null,
    next_action: null,
});

export { promises, store };

export const actions = {
    async get() {
        return await call<Flight>("get");
    },
    async pause() {
        return await call("pause");
    },
    async resume() {
        return await call("resume");
    },
    async advance() {
        return await call("advance");
    },
    async cancel() {
        return await call("cancel");
    },
    async cancelCurrentBoard() {
        return await call("cancel");
    },
    async cancelBoard(board_name: string) {
        return await call("cancel_board", { board_name });
    },
    async cancelCurrentPlacement() {
        return await call("cancel_current_placement");
    },
    async cancelPlacement(board_name: string, placement_name: string) {
        return await call("cancel_placement", { board_name, placement_name });
    },
    async feed() {
        return await call("feed");
    },
    async pick() {
        return await call("pick");
    },
    async markPickFailed() {
        return await call("mark_pick_failed");
    },
    async adjustPickPosition(position: Vec3) {
        return await call("adjust_pick_position", { position });
    },
    async align() {
        return await call("align");
    },
    async adjustAlignment(position: Vec2, rotation: number) {
        return await call("adjust_alignment", { position, rotation });
    },
    async confirm_aligned() {
        return await call("confirm_aligned");
    },
    async place() {
        return await call("place");
    },
    async discard() {
        return await call("discard");
    },
};
