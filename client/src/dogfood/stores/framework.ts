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
    activities: Record<string, Activity>;
    current_activity: string | null;
};

export type Activity<T = unknown> = {
    id: number;
    key: string;
    is_active: boolean;
    running_action: RunningAction | null;
    completed_action: CompletedAction | FailedAction | null;
    failed_actions: Record<string, FailedAction>;
    state: T;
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
    getActivityStack: () => Activity<unknown>[];
    getCurrentActivity: () => Activity<unknown> | null;
    getActivity: <T>(keyOrName: string) => Activity<T> | null;
    runAction: <R = unknown>(
        activity: string,
        action: string,
        args?: unknown[],
        kwargs?: Record<string, unknown>,
    ) => Promise<R>;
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
        runAction: async <R = unknown>(
            activityKey: string,
            action: string,
            args?: unknown[],
            kwargs?: Record<string, unknown>,
        ): Promise<R> => {
            const response = await connectionCall<R>("app.run_action", {
                activity: activityKey,
                action,
                args: args ?? [],
                kwargs: kwargs ?? {},
            });
            return response;
        },
        getCurrentActivity: (): Activity<unknown> | null => {
            const { activities, current_activity } = get();
            if (!current_activity) {
                return null;
            }
            const current = activities[current_activity];
            return current ?? null;
        },
        getActivityStack: (): Activity<unknown>[] => {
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
        getActivity: <T>(keyOrName: string): Activity<T> | null => {
            const { activities, getActivityStack } = get();

            /* Try to find it by absolute key */
            const activity = activities[keyOrName];
            if (activity) {
                return activity as Activity<T>;
            }

            /* Otherwise, find the deepest activity with the given name */
            const stack = getActivityStack();
            for (const activity of stack.reverse()) {
                if (activity.key.endsWith(`/${keyOrName}`)) {
                    return activity as Activity<T>;
                }
            }

            return null;
        },
    };
});

export type ActivityStoreState<T> = Omit<Activity<T>, "state"> & {
    state: T | null;
    run: <R = unknown>(action: string, kwargs?: Record<string, unknown>) => Promise<R>;
};

export function createActivityStore<T>(name: string): IStore<ActivityStoreState<T>> {
    return create<ActivityStoreState<T>>(({ get, set }) => {
        frameworkStore.select(({ getActivity }) => getActivity<T>(name)).subscribe((activity) => set({ ...activity }));
        const { runAction } = frameworkStore.get();

        return {
            id: 0,
            key: "",
            is_active: false,
            running_action: null,
            completed_action: null,
            failed_actions: {},
            state: null,
            run: async <R>(action: string, kwargs: Record<string, unknown> = {}) => {
                return await runAction<R>(name, action, [], kwargs);
            },
        };
    });
}
