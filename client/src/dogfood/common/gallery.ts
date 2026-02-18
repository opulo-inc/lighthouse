/*
 * Copyright (c) 2026 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/** Helpers for creating gallery entries from example data */

import { Path } from "@glimmer/common/path";
import type { IStore } from "@glimmer/common/yrsa";
import type { GalleryEntries, GalleryEntry } from "@glimmer/gallery";
import { Meta } from "@glimmer/rpc";

export type Example<T> = {
    /** The root path from which the example was imported. */
    rootPath: Path;

    /** The original, unmodified import path: "./src/.../example-data/basic_flow/01-measuring.json" */
    importPath: Path;

    /** The relative path, excluding everything until after the import root": "/basic_flow/01-measuring.json" */
    path: Path;

    /** The final part of the path: "01-measuring.json" */
    name: string;

    /** The group (or name of the python test): "basic_flow" */
    group: string;

    /** The json data */
    data: T;
};

export function createExample<T>(rootPath: Path, importPath: string | Path, data: unknown): Example<T> {
    importPath = new Path(importPath);
    const relativePath = new Path(importPath.path.slice(rootPath.path.length + 1));
    const name = relativePath.name;
    const group = relativePath.parts[0] ?? "";

    return {
        rootPath,
        importPath,
        path: relativePath,
        name,
        group,
        data: data as T,
    };
}

export function createExamples<T>(imports: Record<string, { default: unknown }>): Example<T>[] {
    const rootPath = Path.commonAncestor(...Object.keys(imports));
    const examples = Object.entries(imports).map(([importPath, jsonImport]) =>
        createExample(rootPath, importPath, jsonImport.default),
    );
    return examples as Example<T>[];
}

export function examplesToEntries<T>(
    examples: Example<T>[],
    fn: (example: Example<T>) => GalleryEntry,
): GalleryEntries {
    return Object.fromEntries(examples.map((example) => [example.path.path, fn(example)]));
}

export function setupExample<T>(store: IStore<T>, data: T, options?: { busy?: boolean }) {
    Meta.store.set({ busy: options?.busy ?? false });
    store.set(store.getInitial());
    store.set(data);
}
