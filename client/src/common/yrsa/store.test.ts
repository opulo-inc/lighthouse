/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { create, type IStore } from "./store";
import {
    RecordingListener,
    makeCounterState,
    makeExtraState,
    type CounterState,
    type ExtraState,
} from "./test-resources";

suite("yrsa.store", function () {
    test("basics", function () {
        const store = create(makeCounterState);

        assert.equal(store.get().count, 0);

        const { increase, decrease } = store.get();

        increase();
        assert.equal(store.get().count, 1);

        decrease();
        assert.equal(store.get().count, 0);
    });

    test("get", function () {
        const store = create<{ count: number; getInner: () => unknown }>((store) => {
            return {
                count: 0,
                getInner: () => store.get(),
            };
        });

        const state = store.get();
        const innerState = store.get().getInner();

        assert.strictEqual(state, innerState);
    });

    test("getInitial", function () {
        const store = create(makeCounterState);
        const { increase } = store.get();

        increase();
        assert.equal(store.get().count, 1);
        assert.equal(store.getInitial().count, 0);
    });

    test("subscribe", function () {
        const store = create(makeCounterState);
        const { increase, decrease } = store.get();
        const listener = new RecordingListener<CounterState>();

        const unsubscribe = store.subscribe(listener.callback);

        increase();
        assert.equal(listener.callCount, 1);
        assert.equal(listener.state?.count, 1);
        assert.strictEqual(listener.previous, store.getInitial());

        decrease();
        assert.equal(listener.callCount, 2);
        assert.equal(listener.state?.count, 0);

        // Shouldn't receive updates after unsubscribing.
        unsubscribe();
        decrease();
        assert.equal(listener.callCount, 2);
        assert.equal(listener.state?.count, 0);
    });

    test("select", function () {
        const store = create(makeCounterState);
        const listener = new RecordingListener<{ count: number }>();

        const selector = store.select(({ count }) => ({ count }));
        selector.subscribe(listener.callback);
        assert.equal(listener.callCount, 0);

        store.get().increase();
        assert.equal(listener.callCount, 1);
        assert.deepEqual(listener.state, { count: 1 });

        // Test shallow equality - setting count to the *same* value should not
        // invoke the callback.
        store.set(() => ({ count: 1 }));
        assert.equal(listener.callCount, 1);
        assert.deepEqual(listener.state, { count: 1 });

        // ... but setting it to something different *should* invoke the callback
        store.set(() => ({ count: -1 }));
        assert.equal(listener.callCount, 2);
        assert.deepEqual(listener.state, { count: -1 });

        // Changing unrelated data shouldn't invoke the callback
        store.set(() => ({ unrelated: 42 }));
        assert.equal(listener.callCount, 2);
        assert.deepEqual(listener.state, { count: -1 });

        // Unsubscribing should mean the callback is no longer invoked
        selector.dispose();
        store.set(() => ({ count: 42 }));
        assert.equal(listener.callCount, 2);
        assert.deepEqual(listener.state, { count: -1 });
    });

    test("use", function () {
        const store = create(makeCounterState);

        const count = store.leaves.count();
        const increase = store.get().increase;

        assert.equal(count.get(), 0);

        increase();

        assert.equal(count.get(), 1);
    });

    test("composed", function () {
        const store = create((store: IStore<CounterState & ExtraState>) => {
            return {
                ...makeCounterState(store),
                ...makeExtraState(store),
            };
        });
        assert.equal(store.get().extra, "hello");
        store.get().increase();
        assert.equal(store.get().count, 1);
    });
});
