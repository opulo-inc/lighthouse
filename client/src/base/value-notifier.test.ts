/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { RecordNotifier, ValueNotifier, type RecordChangeEventData } from "./value-notifier";

suite("ValueNotifier", function () {
    test("basics", function () {
        const val = new ValueNotifier<string>();
        assert.isUndefined(val.get());

        val.set("hello");
        assert.equal(val.get(), "hello");

        const calls: string[] = [];
        val.onChange((newVal) => {
            calls.push(newVal);
        });

        val.set("world");
        assert.deepEqual(calls, ["world"]);

        // Setting the same value shouldn't trigger change.
        val.set("world");
        assert.deepEqual(calls, ["world"]);

        // Unless you pass force
        val.set("world", true);
        assert.deepEqual(calls, ["world", "world"]);
    });
});

suite("RecordNotifier", function () {
    test("basics", function () {
        const bare = {
            prop1: "abc",
            prop2: 123,
            prop3: [1, 2, 3],
        };

        const val = new RecordNotifier<typeof bare>();
        assert.isUndefined(val.get());

        // Setting the initial value shouldn't create a copy of the value,
        // it should set it directly to the object.
        val.set(bare);
        assert.isTrue(Object.is(val.get(), bare));

        const calls: RecordChangeEventData<typeof bare>[] = [];
        val.onChange(({ value, changedKeys }) => {
            calls.push({ value, changedKeys });
        });

        // Subsequent calls to set should use Object.assign, so bare should
        // remain the same object throughout.
        val.set({ prop1: "def" });
        assert.isTrue(Object.is(val.get(), bare));
        assert.deepEqual(val.get(), {
            prop1: "def",
            prop2: 123,
            prop3: [1, 2, 3],
        });
        assert.deepEqual(calls, [{ value: bare, changedKeys: new Set(["prop1"]) }]);

        // Setting multiple properties should appear in changedKeys
        val.set({ prop1: "def", prop3: [4, 5, 6] });
        assert.deepEqual(calls.at(-1), { value: bare, changedKeys: new Set(["prop1", "prop3"]) });
    });
});
