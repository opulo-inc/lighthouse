/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { BoundedDeque, asArray, sortedUsingNumeric } from "./array";

suite("base.array", function () {
    test("asArray", function () {
        assert.deepEqual(asArray(1), [1]);
        assert.deepEqual(asArray([1, 2, 3]), [1, 2, 3]);
        assert.deepEqual(asArray(new Set([1, 2, 3])), [1, 2, 3]);
        assert.deepEqual(asArray(new Set([1, 2, 3]).values()), [1, 2, 3]);
    });

    test("sortedUsingNumeric", function () {
        assert.deepEqual(sortedUsingNumeric(["1", "10", "2", "3", "a1", "a10", "a3"]), [
            "1",
            "2",
            "3",
            "10",
            "a1",
            "a3",
            "a10",
        ]);
    });

    test("BoundedDeque", function () {
        const q = new BoundedDeque<number>(5);

        q.pushEnd(1, 2, 3, 4, 5, 6);
        assert.deepEqual(q.asArray(), [2, 3, 4, 5, 6]);

        q.pushStart(7);
        assert.deepEqual(q.asArray(), [7, 2, 3, 4, 5]);

        assert.equal(q.popLast(), 5);
        assert.equal(q.popFirst(), 7);
        assert.equal(q.length, 3);
    });
});
