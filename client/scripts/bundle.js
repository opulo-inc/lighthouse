/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import esbuild from "esbuild";
import { CSSMinifyPlugin } from "./esbuild-plugins/css-minify.js";
import { GlimmerGalleryPlugin } from "./esbuild-plugins/glimmer-gallery.js";

export async function bundle(minify = false, options = {}) {
    options = {
        entryPoints: ["src/index.ts"],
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
        plugins: [CSSMinifyPlugin, GlimmerGalleryPlugin],
        ...options,
    };
    return { options: options, context: await esbuild.context(options) };
}
