/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { shallowEqual } from "./shallow-equal";

suite("shallowEqual", function () {
    const obj = { a: 1 };

    test("primitives", function () {
        assert.isTrue(shallowEqual(true, true));
        assert.isFalse(shallowEqual(true, false));

        assert.isTrue(shallowEqual(1, 1));
        assert.isFalse(shallowEqual(1, 2));

        assert.isTrue(shallowEqual("hello", "hello"));
        assert.isFalse(shallowEqual("hello", "world"));
    });

    test("objects", function () {
        assert.isTrue(shallowEqual({}, {}));
        assert.isTrue(shallowEqual({ a: 1 }, { a: 1 }));
        assert.isTrue(shallowEqual({ a: obj }, { a: obj }));
        assert.isFalse(shallowEqual({ a: 1 }, { a: 2 }));
        assert.isFalse(shallowEqual({ a: 1 }, { a: "meep" }));
        assert.isFalse(shallowEqual({ a: 1, b: "one" }, { a: 1, b: "two" }));
        assert.isFalse(shallowEqual({ a: 1, b: "one" }, { a: 1, b: "one", c: 42 }));
    });

    test("arrays", function () {
        assert.isTrue(shallowEqual([], []));
        assert.isTrue(shallowEqual([obj], [obj]));
        assert.isTrue(shallowEqual([1, 2, 3], [1, 2, 3]));
        assert.isFalse(shallowEqual([1, 2, 3], [1, 2]));
        assert.isFalse(shallowEqual([{ a: 1 }], [{ a: 1 }]));
    });

    test("sets", function () {
        const set = (...args: unknown[]): Set<unknown> => new Set(args);
        assert.isTrue(shallowEqual(set(), set()));
        assert.isTrue(shallowEqual(set(1, 2, 3), set(1, 2, 3)));
        assert.isTrue(shallowEqual(set(1, obj), set(1, obj)));
        assert.isFalse(shallowEqual(set(1, 2), set(1, 2, 3)));
    });

    test("maps", function () {
        const map = (...args: [unknown, unknown][]): Map<unknown, unknown> => new Map(args);
        assert.isTrue(shallowEqual(map(), map()));
        assert.isTrue(shallowEqual(map([1, "a"], [2, "b"]), map([1, "a"], [2, "b"])));
        assert.isFalse(shallowEqual(map([1, "a"], [2, "b"]), map([1, "a"], [3, "b"])));
        assert.isFalse(shallowEqual(map([1, "a"], [2, "b"]), map([1, "a"], [2, "c"])));
    });

    test("mixed", function () {
        assert.isFalse(shallowEqual(["a", 1], { a: 1 }));
    });
});
