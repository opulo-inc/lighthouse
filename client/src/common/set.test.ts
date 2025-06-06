/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import {
    difference,
    hasAny,
    intersection,
    isDisjointFrom,
    isSubsetOf,
    isSupersetOf,
    symmetricDifference,
    union,
} from "./set";

function s<T>(...args: T[]): Set<T> {
    return new Set<T>(args);
}

suite("set", function () {
    test("hasAny", function () {
        assert.isFalse(hasAny([], 1, 2, 3));
        assert.isTrue(hasAny([1, 2, 3], 1));
        assert.isTrue(hasAny([1, 2, 3], 5, 4, 3));
        assert.isFalse(hasAny([1, 2, 3], 6, 5, 4));
    });

    test("isSubsetOf()", function () {
        assert.isTrue(isSubsetOf(s(1, 2, 3), s(1, 2, 3, 4)));
        assert.isFalse(isSubsetOf(s(1, 2, 3), s(1, 2, 4)));
    });

    test("isSupersetOf()", function () {
        assert.isTrue(isSupersetOf(s(1, 2, 3, 4), s(1, 2, 3)));
        assert.isFalse(isSupersetOf(s(1, 2, 3), s(1, 2, 4)));
    });

    test("isDisjointFrom()", function () {
        assert.isTrue(isDisjointFrom(s(1, 2), s(3, 4)));
        assert.isFalse(isDisjointFrom(s(1, 2, 3), s(3, 4)));
    });

    test("union()", function () {
        assert.deepEqual(union(s(1, 2, 3), s(3, 4)), s(1, 2, 3, 4));
    });

    test("intersection()", function () {
        assert.deepEqual(intersection(s(1, 2, 3), s(2, 3, 4, 5)), s(2, 3));
    });

    test("symmetricDifference()", function () {
        assert.deepEqual(symmetricDifference(s(1, 2, 3), s(2, 3, 4, 5)), s(1, 4, 5));
    });

    test("difference()", function () {
        assert.deepEqual(difference(s(1, 2, 3), s(2, 3, 4, 5)), s(1));
    });
});
