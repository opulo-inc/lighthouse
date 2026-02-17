/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import type { Plugin, PluginBuild } from "esbuild";
import { globby } from "globby";
import * as NodePath from "node:path";

export const ImportGlobPlugin: Plugin = {
    name: "ImportGlob",
    setup(build: PluginBuild) {
        const projectRoot = process.cwd();

        build.onResolve({ filter: /(^glob:)|(\*)/ }, (args) => {
            const cleanedPattern = args.path.replace(/^glob:/, "");
            const resolvedPattern = NodePath.resolve(args.resolveDir, cleanedPattern);
            return {
                path: resolvedPattern,
                namespace: "import-glob",
                pluginData: { pattern: cleanedPattern, resolveDir: args.resolveDir, importer: args.importer },
            };
        });

        build.onLoad({ filter: /.*/, namespace: "import-glob" }, async ({ path }) => {
            const globbedPaths = Array.from(await globby(path, { cwd: projectRoot })).sort();

            // Use relative paths for the generated import names to make sure they are consistent regardless of where
            // this is built.
            const relativePaths = globbedPaths.map((p) => NodePath.relative(projectRoot, p));

            const contents =
                relativePaths.map((path, index) => `import * as __glob_${index} from "./${path}";`).join("\n") +
                `\nexport default {\n` +
                relativePaths.map((path, index) => `\t"./${path}": __glob_${index},`).join("\n") +
                `\n};\n`;

            return {
                contents,
                resolveDir: projectRoot,
            };
        });
    },
};
