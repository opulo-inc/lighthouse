/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import esbuild, { type BuildOptions } from "esbuild";
import { copy } from "esbuild-plugin-copy";
import { GlimmerGalleryPlugin } from "./esbuild-plugins/glimmer-gallery.ts";
import { ImportGlobPlugin } from "./esbuild-plugins/import-glob.ts";

export async function bundle(minify = false, options = {}) {
    const mergedOptions: BuildOptions = {
        entryPoints: [{ out: "glimmer", in: "src/main.ts" }],
        outdir: "dist",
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
        plugins: [
            ImportGlobPlugin,
            GlimmerGalleryPlugin,
            copy({
                assets: [{ from: "www/**/*", to: "." }],
            }),
        ],
        ...options,
    };
    const context = await esbuild.context(mergedOptions);
    return { options: mergedOptions, context };
}
