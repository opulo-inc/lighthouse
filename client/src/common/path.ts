/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Basic utilities for working with filesystem-like Paths, such as `/root/child/item.ext`.
 *
 * This is largely based on Python's `pathlib` module, but simplified as it's just being used to do basic things like
 * split paths, list parents, etc. and not actually used for any interaction with the filesystem.
 *
 * Refs:
 * - https://docs.python.org/3/library/pathlib.html
 */
export class Path {
    public readonly path: string;
    public readonly root: "." | "/" | "";
    public readonly parts: string[];

    constructor(...segments: (string | Path)[]) {
        const path = joinPaths(segments);

        const [root, tail] = splitRoot(path);
        this.root = root;
        this.parts = tail ? splitPath(tail) : [];
        this.path = unsplitPath(this.root, this.parts);
    }

    toString(): string {
        return this.path;
    }

    get isEmpty(): boolean {
        return this.parts.length == 0;
    }

    get name(): string {
        return this.parts.at(-1) ?? "";
    }

    /** The final path component, minus its last suffix. */
    get stem(): string {
        const { name } = this;
        const i = name.lastIndexOf(".");
        if (i > 0 && i < name.length - 1) {
            return name.slice(0, i);
        }
        return name;
    }

    /** The final component's last suffix, if any. Includes leading period */
    get suffix(): string {
        const { name } = this;
        const i = name.lastIndexOf(".");
        if (i > 0 && i < name.length - 1) {
            return name.slice(i);
        }
        return "";
    }

    get parent(): Path {
        const { root, parts, isEmpty } = this;
        if (isEmpty) {
            return this;
        }

        const parentParts = parts.slice(0, -1);
        const parentPathString = unsplitPath(root, parentParts);
        const parentPath = new Path(parentPathString);
        return parentPath;
    }

    get parents() {
        const { root, parts, isEmpty } = this;
        if (isEmpty) {
            return [];
        }

        const tail = parts.slice(0, -1);
        const parents = [];

        while (tail.length) {
            const parent = new Path(unsplitPath(root, tail));
            parents.push(parent);
            tail.pop();
        }

        if (root) {
            parents.push(new Path(unsplitPath(root, [])));
        } else {
            parents.push(new Path(unsplitPath(".", [])));
        }

        return parents;
    }

    join(...others: (string | Path)[]) {
        return new Path(this, ...others);
    }

    withName(name: string) {
        const { root, parts, isEmpty } = this;
        if (isEmpty) {
            throw Error("empty path has no name");
        }
        const newParts = [...parts.slice(0, -1), name];
        return new Path(unsplitPath(root, newParts));
    }

    withStem(stem: string) {
        const { suffix } = this;
        if (!suffix) {
            return this.withName(stem);
        }
        return this.withName(stem + suffix);
    }

    withSuffix(suffix: string) {
        const { stem } = this;
        return this.withName(stem + suffix);
    }

    localeCompare(other: string | Path): number {
        return this.path.localeCompare(other.toString());
    }

    /** Static methods */

    static commonAncestor(...paths: (string | Path)[]): Path {
        const paths_ = paths.map((p) => new Path(p));
        const minParts = Math.min(...paths_.map((p) => p.parts.length));
        const firstPath = paths_[0];
        if (firstPath == null || minParts == 0) {
            return new Path("");
        }

        if (!paths_.every((p) => p.root == firstPath.root)) {
            return new Path("");
        }

        const commonParts: string[] = [];
        for (const part of firstPath.parts.slice(0, minParts)) {
            if (!paths_.every((p) => p.parts[commonParts.length] == part)) {
                break;
            }
            commonParts.push(part);
        }

        return new Path(firstPath.root, ...commonParts);
    }
}

function splitRoot(path: string): ["." | "/" | "", string] {
    if (path.at(0) == "/") {
        return ["/", path.slice(1)];
    } else {
        return ["", path];
    }
}

function splitPath(path: string): string[] {
    const parts = path.split("/").filter((part) => part != "" && part != ".");
    return parts;
}

function unsplitPath(root: string, parts: string[]): string {
    const tail = parts.filter((part) => part != "" && part != "/" && part != ".").join("/");
    if (root) {
        return root + tail;
    }
    return tail;
}

function joinPaths(paths: (string | Path)[]): string {
    if (paths.length == 0) {
        return "";
    }
    if (paths.length == 1 && paths[0]) {
        return paths[0]?.toString();
    }

    let path = "";
    for (const b_ of paths) {
        const b = b_.toString();
        if (!b) {
            continue;
        } else if (!path) {
            path = b;
        } else if (b.at(0) == "/") {
            path = b;
        } else if (path.at(-1) == "/") {
            path += b;
        } else {
            path += "/" + b;
        }
    }
    return path;
}
