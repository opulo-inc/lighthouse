/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { combine } from "./combine";
import { create } from "./store";
import { makeCounterState, makeExtraState } from "./test-resources";

suite("yrsa.combine", function () {
    test("combine()", function () {
        const store = create(combine(makeCounterState, makeExtraState));
        assert.equal(store.get().extra, "hello");
        store.get().increase();
        assert.equal(store.get().count, 1);
    });
});
