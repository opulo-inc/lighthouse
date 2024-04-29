/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { DeferredPromise } from "./async";
import type { Event } from "./events";
import { observable, observableRecord, type RecordChangeEvent, type RecordChangeEventData } from "./observable";

class TestObservable {
    @observable()
    exampleValue: string = "";
    onExampleValueChange!: Event<string>;
}

suite("@observable", function () {
    test("basics", async function () {
        const inst = new TestObservable();
        assert.equal(inst.exampleValue, "");

        inst.exampleValue = "hello!";
        assert.equal(inst.exampleValue, "hello!");

        const called = new DeferredPromise();
        inst.onExampleValueChange((v) => {
            called.resolve(v);
        });

        inst.exampleValue = "world!";

        assert.equal(await called, "world!");
    });
});

type ExampleRecord = {
    prop1: string;
    prop2: number;
};

class TestObservableRecord {
    @observableRecord()
    exampleRecord: ExampleRecord = { prop1: "abc", prop2: 42 };
    onExampleRecordChange!: RecordChangeEvent<ExampleRecord>;
}

suite("@observableRecord", function () {
    test("basics", async function () {
        const inst = new TestObservableRecord();
        assert.deepEqual(inst.exampleRecord, { prop1: "abc", prop2: 42 });

        inst.exampleRecord = { ...inst.exampleRecord, prop1: "def" };
        assert.deepEqual(inst.exampleRecord, { prop1: "def", prop2: 42 });

        const called = new DeferredPromise<RecordChangeEventData<ExampleRecord>>();
        inst.onExampleRecordChange((v) => {
            called.resolve(v);
        });

        inst.exampleRecord = { prop2: 99 } satisfies Partial<ExampleRecord> as ExampleRecord;
        const { value, changedKeys } = await called;
        assert.deepEqual(changedKeys, new Set(["prop2"]));
        assert.equal(value.prop2, 99);
    });
});
