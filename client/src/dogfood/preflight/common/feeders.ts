/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

export type FeederSummary = {
    state: "initial" | "present" | "confirmed";
    name: string;
    nozzle: string;
    part: string;
    position: Vec3 | null;
};

export type PresentFeederSummary = FeederSummary & {
    state: "present";
};

export type ConfirmedFeederSummary = FeederSummary & {
    state: "confirmed";
    position: Vec3;
};

export const emptyFeederSummary = (): FeederSummary => ({
    state: "initial",
    name: "",
    nozzle: "",
    part: "",
    position: null,
});

export const emptyPresentFeederSummary = (): PresentFeederSummary => ({
    ...emptyFeederSummary(),
    state: "present",
});

export const emptyConfirmedFeederSummary = (): ConfirmedFeederSummary => ({
    ...emptyFeederSummary(),
    state: "confirmed",
    position: [0, 0, 0],
});
