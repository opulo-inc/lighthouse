/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { hasAny } from "./set";

suite("set", function () {
    test("hasAny", function () {
        assert.isFalse(hasAny([], 1, 2, 3));
        assert.isTrue(hasAny([1, 2, 3], 1));
        assert.isTrue(hasAny([1, 2, 3], 5, 4, 3));
        assert.isFalse(hasAny([1, 2, 3], 6, 5, 4));
    });
});
