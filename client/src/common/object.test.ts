/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { getByPath, setByPath, unflatten } from "./object";

suite("object", function () {
    test("getByPath()", function () {
        const example = {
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
        (example.a.ac.acb as any) = undefined;
        assert.equal(getByPath(example, "a.ac.acb"), undefined);
        assert.equal(getByPath(example, "a.ac.acb", "hello"), "hello");
    });
    test("setByPath()", function () {
        const example = {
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

        setByPath(example, "b", "hello");
        assert.equal(example.b, "hello");
        setByPath(example, "a.aa", 12);
        assert.equal(example.a.aa, 12);
        setByPath(example, "a.ac.acb", "moop");
        assert.equal(example.a.ac.acb, "moop");
    });
    test("unflatten()", function () {
        const example = {
            "a.aa": 3,
            "a.ab": "string",
            "a.ac.aca": true,
            "a.ac.acb": "meep",
            b: "string",
            c: [1, 2],
            4: "hello",
        };

        const result = unflatten<string, any>(example);

        assert.deepEqual(result, {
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
        });
    });
});
