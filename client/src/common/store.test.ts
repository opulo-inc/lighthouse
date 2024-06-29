/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import sinon from "sinon";
import { attachedStore, Store } from "./store";
import type { RecordChangeEventData } from "./value-notifier";

type ExampleState = {
    name: string;
    count: number;
};

suite("Store", function () {
    test("basics", function () {
        const store = new Store<ExampleState>({ name: "one", count: 1 });
        assert.deepEqual(store.state, { name: "one", count: 1 });

        store.state = { name: "two" };
        assert.deepEqual(store.state, { name: "two", count: 1 }, "should merge on set");
    });

    test("onStateChange()", function () {
        const store = new Store<ExampleState>({ name: "one", count: 1 });
        const calls: Array<Set<PropertyKey> | undefined> = [];

        store.onStateChange(({ changedKeys }) => {
            calls.push(changedKeys);
        });

        store.state = { name: "two" };

        assert.lengthOf(calls, 1);
        assert.deepEqual(calls[0], new Set(["name"]));
    });

    test("notifyStateChange()", function () {
        const store = new Store<ExampleState>({ name: "one", count: 1 });
        const calls: Array<Set<PropertyKey> | undefined> = [];

        store.onStateChange(({ changedKeys }) => {
            calls.push(changedKeys);
        });

        store.notifyStateChange(new Set(["other"]));

        assert.lengthOf(calls, 1);
        assert.deepEqual(calls[0], new Set(["other"]));
    });

    test("attachStore(), detachStore()", function () {
        const storeA = new Store<ExampleState>({ name: "one", count: 1 });
        const storeB = new Store<ExampleState>({ name: "two", count: 2 });
        const listenerA = sinon.spy();
        const listenerB = sinon.spy();
        storeA.onStateChange(listenerA);
        storeB.onStateChange(listenerB);

        storeA.attachStore(storeB);

        storeA.notifyStateChange();
        assert.isTrue(listenerA.called);
        assert.isFalse(listenerB.called, "changes on parent shouldn't notify child");

        listenerA.resetHistory();

        storeB.notifyStateChange();
        assert.isTrue(listenerB.called);
        assert.isTrue(listenerA.called, "changes on child should notify parent");
        const changedKeys = (listenerA.args[0]![0] as RecordChangeEventData<ExampleState>).changedKeys;
        assert.deepEqual(changedKeys, new Set([attachedStore]));

        listenerA.resetHistory();

        storeA.detachStore(storeB);
        storeB.notifyStateChange();
        assert.isFalse(listenerA.called, "changes on child shouldn't notify after detach");
    });

    test("attachStore() with watchKeys", function () {
        const storeA = new Store<ExampleState>({ name: "one", count: 1 });
        const storeB = new Store<ExampleState>({ name: "two", count: 2 });
        const listenerA = sinon.spy();
        storeA.onStateChange(listenerA);

        storeA.attachStore(storeB, { watchKeys: ["name", "other"] });

        storeB.state = { count: 3 };
        assert.isFalse(listenerA.called, "should not call listener if a non-watched key changed");

        storeB.state = { name: "three" };
        assert.isTrue(listenerA.called, "should call listener when a watched key changed");

        listenerA.resetHistory();
        storeB.notifyStateChange(new Set(["other"]));
        assert.isTrue(listenerA.called, "should call listener with notifyStateChange");
    });

    test("attachStore() with notifyKeys", function () {
        const storeA = new Store<ExampleState>({ name: "one", count: 1 });
        const storeB = new Store<ExampleState>({ name: "two", count: 2 });
        const calls: Array<Set<PropertyKey> | undefined> = [];

        storeA.onStateChange(({ changedKeys }) => {
            calls.push(changedKeys);
        });

        storeA.attachStore(storeB, { notifyKeys: ["child"] });
        storeB.state = { count: 3 };

        assert.lengthOf(calls, 1);
        assert.deepEqual(calls[0], new Set(["child"]));
    });
});
