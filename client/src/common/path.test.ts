/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { Path } from "./path";

suite("Path", function () {
    test("construct", function () {
        function assertParse(src: string, root: string, parts: string[], expected: string) {
            const path = new Path(src);
            assert.equal(path.root, root, "root");
            assert.sameOrderedMembers(path.parts, parts, "parts");
            assert.equal(path.path, expected, "path");
        }
        assertParse("", "", [], "");
        assertParse("a", "", ["a"], "a");
        assertParse("a/", "", ["a"], "a");
        assertParse("a/b", "", ["a", "b"], "a/b");
        assertParse("a/b/", "", ["a", "b"], "a/b");
        assertParse("a/b/c/d", "", ["a", "b", "c", "d"], "a/b/c/d");
        assertParse("a/b//c/d", "", ["a", "b", "c", "d"], "a/b/c/d");
        assertParse("a/b/c/d", "", ["a", "b", "c", "d"], "a/b/c/d");
        assertParse(".", "", [], "");
        assertParse("././b", "", ["b"], "b");
        assertParse("a/./b", "", ["a", "b"], "a/b");
        assertParse("a/./.", "", ["a"], "a");
        assertParse("/a/b", "/", ["a", "b"], "/a/b");
    });

    test("joined", function () {
        function assertJoined(src: (string | Path)[], root: string, parts: string[], expected: string) {
            const path = new Path(...src);
            assert.equal(path.root, root, "root");
            assert.sameOrderedMembers(path.parts, parts, "parts");
            assert.equal(path.path, expected, "path");
        }
        assertJoined([""], "", [], "");
        assertJoined(["", "a"], "", ["a"], "a");
        assertJoined(["", "./a"], "", ["a"], "a");
        assertJoined(["", "a", "b"], "", ["a", "b"], "a/b");
        assertJoined([".", "a"], "", ["a"], "a");
        assertJoined([".", "./a"], "", ["a"], "a");
        assertJoined(["", "a", "/b"], "/", ["b"], "/b");
        assertJoined(["a", "b"], "", ["a", "b"], "a/b");
        assertJoined(["/", "a", "b"], "/", ["a", "b"], "/a/b");
        assertJoined(["/", new Path("a/b"), "c"], "/", ["a", "b", "c"], "/a/b/c");
    });

    test("name", function () {
        assert.equal(new Path("").name, "");
        assert.equal(new Path(".").name, "");
        assert.equal(new Path("/a").name, "a");
        assert.equal(new Path("/a/b").name, "b");
        assert.equal(new Path("/a/b/.").name, "b");
    });

    test("stem", function () {
        assert.equal(new Path("").stem, "");
        assert.equal(new Path(".").stem, "");
        assert.equal(new Path("/a").stem, "a");
        assert.equal(new Path("/a/b").stem, "b");
        assert.equal(new Path("/a/b/.").stem, "b");
        assert.equal(new Path("/a/b/c.").stem, "c.");
        assert.equal(new Path("/a/b/c.ext").stem, "c");
    });

    test("parent", function () {
        function assertParent(src: string, expected: string) {
            const path = new Path(src);
            const parent = path.parent.path;
            assert.equal(parent, expected);
        }

        assertParent("", "");
        assertParent(".", "");
        assertParent("./a", "");
        assertParent("/", "/");
        assertParent("/a", "/");
        assertParent("/a/.", "/");
        assertParent("/a/b", "/a");
        assertParent("/a/b/c", "/a/b");
        assertParent("/a/b/c/", "/a/b");
        assertParent("/a/b/c.ext", "/a/b");
    });

    test("parents", function () {
        function assertParents(src: string, expected: string[]) {
            const path = new Path(src);
            const parents = path.parents.map((p) => p.path);
            assert.sameOrderedMembers(parents, expected);
        }

        assertParents("", []);
        assertParents(".", []);
        assertParents("./a", [""]);
        assertParents("./a/b", ["a", ""]);
        assertParents("/a", ["/"]);
        assertParents("/a/b/c/d/e.ext", ["/a/b/c/d", "/a/b/c", "/a/b", "/a", "/"]);
    });

    test("commonAncestor", function () {
        function assertCommonAncestor(src: (string | Path)[], expected: string) {
            const ancestor = Path.commonAncestor(...src).path;
            assert.equal(ancestor, expected);
        }

        assertCommonAncestor([""], "");
        assertCommonAncestor(["", ""], "");
        assertCommonAncestor(["a", "a"], "a");
        assertCommonAncestor(["a", "b"], "");
        assertCommonAncestor(["a/b", "a/b"], "a/b");
        assertCommonAncestor(["a/b", "a/c"], "a");
        assertCommonAncestor(["a/b/c/d", "a/b/c/d"], "a/b/c/d");
        assertCommonAncestor(["a/b/c/d", "a/b/c/e"], "a/b/c");
        assertCommonAncestor(["/a/b/c/d", "/a/b/c/e"], "/a/b/c");
        assertCommonAncestor(["./a/b/c/d", "./a/b/c/e"], "a/b/c");
    });
});
