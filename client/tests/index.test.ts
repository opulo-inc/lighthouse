/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { assert } from "@esm-bundle/chai";

import { VERSION } from "../src";

suite("glimmer", function () {
    test(".VERSION", function () {
        assert.isString(VERSION);
    });
});
