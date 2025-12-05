/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Path } from "@glimmer/common/path";
import { create, type IStore } from "@glimmer/common/yrsa";
import { connectionCall, subscribeOnConnect } from "@glimmer/stores/connection";
import type { ExceptionInfo } from "../common/exception-info";

export type Application = {
    start_time: number;
    activities: Record<string, ActivitySummary>;
    current_activity: string | null;
};

export type ActivitySummary<T = unknown> = {
    meta: ActivityMeta;
    state: T;
};

export type ActivityMeta = {
    id: number;
    key: string;
    name: string;
    is_current: boolean;
    running_action: RunningAction | null;
    failed_actions: Record<string, FailedAction>;
    completed_action: CompletedAction | FailedAction | null;
};

export type ActionCommon = {
    id: number;
    name: string;
    started: number;
};

export type RunningAction = ActionCommon;

export type CompletedAction = ActionCommon & {
    finished: number;
};

export type FailedAction = CompletedAction & {
    error: ExceptionInfo;
};

export type Action = RunningAction | CompletedAction | FailedAction;

export type FrameworkState = Application;
export type FrameworkActions = {
    initialize: () => void;
    getState: () => Promise<void>;
    getActivityStack: () => ActivitySummary<unknown>[];
    getCurrentActivity: () => ActivitySummary<unknown> | null;
    getActivity: <T>(keyOrName: string) => ActivitySummary<T> | null;
};

export const frameworkStore = create<FrameworkState & FrameworkActions>(({ get, set }) => {
    return {
        start_time: 0,
        activities: {},
        current_activity: null,

        /* actions */

        initialize: () => {
            subscribeOnConnect<[Application]>(
                "app.changed",
                ([state]) => {
                    set(state);
                },
                async () => {
                    await get().getState();
                },
            );
        },
        getState: async () => {
            const state = await connectionCall<Application>("app.state");
            set(state);
        },
        getCurrentActivity: (): ActivitySummary<unknown> | null => {
            const { activities, current_activity } = get();
            if (!current_activity) {
                return null;
            }
            const current = activities[current_activity];
            return current ?? null;
        },
        getActivityStack: (): ActivitySummary<unknown>[] => {
            const { activities, current_activity } = get();
            if (!current_activity) {
                return [];
            }

            const path = new Path(current_activity);
            const paths = [path, ...path.parents];

            const activityStack = paths
                .slice(0, -1) // exclude `/`, since there's not "root" activity.
                .map((path) => activities[path.toString()])
                .filter((activity) => activity !== undefined)
                .reverse();

            return activityStack;
        },
        getActivity: <T>(keyOrName: string): ActivitySummary<T> | null => {
            const { activities, getActivityStack } = get();

            /* Try to find it by absolute key */
            const activity = activities[keyOrName];
            if (activity) {
                return activity as ActivitySummary<T>;
            }

            /* Otherwise, find the deepest activity with the given name */
            const stack = getActivityStack();
            for (const activity of stack.reverse()) {
                if (activity.meta.name == keyOrName) {
                    return activity as ActivitySummary<T>;
                }
            }

            return null;
        },
    };
});

export type RunAction = <R = unknown>(action: string, kwargs?: Record<string, unknown>) => Promise<R>;

export type ActivityStoreState<T> = Omit<ActivitySummary<T>, "state"> & {
    state: T | null;
    run: RunAction;
};

export function createActivityStore<T>(name: string): IStore<ActivityStoreState<T>> {
    return create<ActivityStoreState<T>>(({ get, set }) => {
        frameworkStore
            .select(({ getActivity }) => getActivity<T>(name))
            .subscribe((activity) => {
                set({ ...activity });
            });

        return {
            meta: {
                id: 0,
                key: "",
                name: "",
                is_current: false,
                running_action: null,
                completed_action: null,
                failed_actions: {},
            },
            state: null,
            run: (async (action: string, kwargs: Record<string, unknown> = {}) => {
                const response = await connectionCall(`app.${name}.${action}`, {
                    activity_key: get().meta.key,
                    ...kwargs,
                });
                return response;
            }) as RunAction,
        };
    });
}
