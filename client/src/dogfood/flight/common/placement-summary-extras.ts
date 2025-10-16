/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { mapValues } from "@glimmer/common/object";
import { humanize } from "@glimmer/common/string";
import { StateOrderInverse, type Phase, type PlacementSummary, type State } from "./placement-summary";

export default function extras(placement: PlacementSummary | null): PlacementSummaryExtras {
    return new PlacementSummaryExtras(placement);
}

export class PlacementSummaryExtras {
    constructor(public readonly placement: PlacementSummary | null) {}

    get state(): State {
        return this.placement?.state ?? "initial";
    }

    get name(): string {
        return this.placement?.name ?? "";
    }

    get board_name(): string {
        return this.placement?.board_name ?? "";
    }

    get humanizedState(): string {
        if (!this.placement) {
            return "";
        }
        let { state, cancelled_from } = this.placement;
        if (state == "cancelled" && cancelled_from) {
            state = cancelled_from;
        }
        return humanize(state);
    }

    get feedStatus(): StepStatus {
        return _mapStateToStatus(this.state, "feeding", "feed_failed");
    }

    get pickStatus(): StepStatus {
        return _mapStateToStatus(this.state, "picking", "pick_failed");
    }

    get alignStatus(): StepStatus {
        return _mapStateToStatus(this.state, "aligning", "align_failed");
    }

    get placeStatus(): StepStatus {
        return _mapStateToStatus(this.state, "placing", "place_failed");
    }

    get isCompleted(): boolean {
        return this.state === "placed" || this.state === "cancelled";
    }

    get isCancellable(): boolean {
        return !this.isCompleted;
    }

    get isInProgress(): boolean {
        return this.state != "initial" && !this.isCompleted;
    }

    get pausePointKeys(): Record<Phase, string> {
        const root = `${this.board_name},${this.name}`;
        return {
            feed: `${root},feed`,
            pick: `${root},pick`,
            align: `${root},align`,
            place: `${root},place`,
        };
    }

    getPausePoints = (pausePoints: Record<string, boolean>): Record<Phase, boolean> => {
        return mapValues(this.pausePointKeys, (key) => pausePoints[key] ?? false);
    };
}

export type StepStatus = "not_started" | "before" | "during" | "failed" | "after";

function _mapStateToStatus(state: State, during: State, failed: State): StepStatus {
    const duringIndex = StateOrderInverse[during];
    const failedIndex = StateOrderInverse[failed];
    const currentIndex = StateOrderInverse[state];

    if (currentIndex < duringIndex - 1) {
        return "not_started";
    }
    if (currentIndex < duringIndex) {
        return "before";
    }
    if (currentIndex == duringIndex) {
        return "during";
    }
    if (currentIndex == failedIndex) {
        return "failed";
    }

    return "after";
}
