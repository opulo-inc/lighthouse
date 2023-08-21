/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { assert } from "@esm-bundle/chai";

import { glimmer_version } from "../src";

suite("example", function () {
    test(".glimmer_version", function () {
        assert.isString(glimmer_version);
    });
});
