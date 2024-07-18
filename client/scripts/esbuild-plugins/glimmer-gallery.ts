/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import type { Plugin, PluginBuild } from "esbuild";
import { globby } from "globby";
import path from "node:path";

// Discovers and automatically wires up .gallery.ts modules
export const GlimmerGalleryPlugin: Plugin = {
    name: "GlimmerGalleryPlugin",
    setup(build: PluginBuild) {
        build.onResolve({ filter: /gallery-entries\.generated/ }, (args) => ({
            path: args.path,
            namespace: "gallery",
            pluginData: { resolveDir: args.resolveDir },
        }));

        build.onLoad({ filter: /.*/, namespace: "gallery" }, async (args) => {
            const imports: string[] = [];
            const items: string[] = [];

            const paths = Array.from(await globby("./src/**/*.gallery.ts")).sort();

            for (const p of paths) {
                const name = path.basename(p, ".gallery.ts");
                const group = p.split(path.sep).at(2);
                const importName = name.replaceAll("-", "_") + "Gallery";
                const importPath = p.replace("./src", "@glimmer");
                imports.push(`import {default as ${importName}} from "${importPath}";`);
                items.push(`{name: "${name}", group: "${group}", path: "${importPath}", entries: ${importName}}`);
            }

            const importsStr = imports.join("\n");
            const exportsStr = `export default [ ${items.join(",\n")} ];`;
            const contents = [importsStr, exportsStr].join("\n");

            return {
                contents: contents,
                resolveDir: args.pluginData.resolveDir,
            };
        });
    },
};
