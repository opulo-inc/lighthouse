/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { getByPath } from "./object";

const sym = Symbol("meep");

suite("base.object", function () {
    test("getByPath", function () {
        type ExampleNestedObject = {
            a?: {
                aa: number;
                ab: string;
                ac: { aca: boolean; acb?: string };
            };
            b: string;
            c: [number, number];
            d?: boolean;
            [sym]?: unknown;
            4: string;
        };
        const example: ExampleNestedObject = {
            a: {
                aa: 3,
                ab: "string",
                ac: {
                    aca: true,
                    acb: "meep",
                },
            },
            b: "string",
            c: [1, 2],
            4: "hello",
        };

        assert.equal(getByPath(example, "a.aa"), 3);
        assert.equal(getByPath(example, "d"), undefined);
        assert.equal(getByPath(example, "d", true), true);
        assert.equal(getByPath(example, "a.ac.acb"), "meep");
        delete example.a!.ac.acb;
        assert.equal(getByPath(example, "a.ac.acb"), undefined);
        assert.equal(getByPath(example, "a.ac.acb", "hello"), "hello");
    });
});
