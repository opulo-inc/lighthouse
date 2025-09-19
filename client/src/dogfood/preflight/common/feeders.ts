/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { Vec3 } from "@glimmer/dogfood/common/geometry";

export type Feeders = {
    feeders: Record<string, Feeder>;
};

export type PendingFeeders = {
    initial: Feeders;
    present_feeders: Record<string, PresentFeeder>;
    confirmed_feeders: Record<string, ConfirmedFeeder>;
};

export type ConfirmedFeeders = {
    initial: Feeders;
    feeders: Record<string, ConfirmedFeeder>;
};

export type Feeder = {
    name: string;
    nozzle: string;
    part: string;
    position: Vec3 | null;
};

export type PresentFeeder = {
    initial: Feeder;
    position: Vec3 | null;
};

export type ConfirmedFeeder = {
    initial: Feeder;
    position: Vec3;
};

export function isPresentFeeder(feeder: Feeder | PresentFeeder): feeder is PresentFeeder {
    return (feeder as PresentFeeder).initial !== undefined;
}

export const emptyFeeder = (): Feeder => ({
    name: "",
    nozzle: "",
    part: "",
    position: null,
});

export const emptyPresentFeeder = (initial?: Feeder) => ({
    initial: initial ?? emptyFeeder(),
    position: null,
});

export const emptyConfirmedFeeder = (initial?: Feeder) => ({
    initial: initial ?? emptyFeeder(),
    position: [0, 0, 0],
});
