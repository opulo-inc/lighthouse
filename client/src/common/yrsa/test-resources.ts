/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type StateCreator } from "./store";

export type CounterState = {
    count: number;
    unrelated: number;
    increase: () => void;
    decrease: () => void;
};

export const makeCounterState: StateCreator<CounterState> = ({ set }) => {
    return {
        count: 0,
        unrelated: 0,
        increase: () => set(({ count }) => ({ count: count + 1 })),
        decrease: () => set(({ count }) => ({ count: count - 1 })),
    };
};

export type ExtraState = {
    extra: string;
};

export const makeExtraState: StateCreator<ExtraState> = ({ set }) => {
    return {
        extra: "hello",
        changeExtra: () => set(() => ({ extra: "meep!" })),
    };
};

export class RecordingListener<T> {
    state?: T;
    previous?: T;
    callCount: number = 0;

    callback = (state: T, previous: T) => {
        this.callCount++;
        this.state = state;
        this.previous = previous;
    };
}
