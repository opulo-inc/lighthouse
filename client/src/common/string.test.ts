/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { stripEnd, stripStart } from "./string";

suite("string", function () {
    test("stripEnd()", function () {
        assert.equal(stripEnd("hello?", "?"), "hello");
        assert.equal(stripEnd("hello????", "?"), "hello");
        assert.equal(stripEnd("hello!?!?", "!?"), "hello");
    });

    test("stripStart()", function () {
        assert.equal(stripStart("?hello", "?"), "hello");
        assert.equal(stripStart("????hello", "?"), "hello");
        assert.equal(stripStart("!?!?hello", "!?"), "hello");
    });
});
