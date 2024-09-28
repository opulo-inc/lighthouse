/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import fs from "node:fs";
import { fileURLToPath } from "url";

import esbuild, { type BuildOptions } from "esbuild";
import { GlimmerGalleryPlugin } from "./esbuild-plugins/glimmer-gallery.ts";

export async function bundle(minify = false, options = {}) {
    ensureDist();

    const mergedOptions: BuildOptions = {
        entryPoints: ["src/main.ts"],
        outfile: "dist/glimmer.js",
        bundle: true,
        format: "esm",
        target: "es2022",
        keepNames: true,
        minify: minify,
        sourcemap: true,
        loader: {
            ".js": "ts",
            ".css": "text",
        },
        plugins: [GlimmerGalleryPlugin],
        ...options,
    };
    return { options: mergedOptions, context: await esbuild.context(mergedOptions) };
}

function ensureDist() {
    const dir = fileURLToPath(new URL("../dist", import.meta.url));
    if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir);
    }
}
