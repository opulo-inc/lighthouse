/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import type { Plugin, PluginBuild } from "esbuild";
import { globby } from "globby";

export const ImportGlobPlugin: Plugin = {
    name: "ImportGlob",
    setup(build: PluginBuild) {
        build.onResolve({ filter: /(^glob:)|(\*)/ }, (args) => ({
            path: args.path,
            namespace: "import-glob",
            pluginData: { pattern: args.path, resolveDir: args.resolveDir },
        }));

        build.onLoad({ filter: /.*/, namespace: "import-glob" }, async (args) => {
            const { pattern, resolveDir } = args.pluginData as { pattern: string; resolveDir: string };

            let cleanedPattern = pattern.replace(/^glob:/, "");

            const globbedPaths = Array.from(await globby(cleanedPattern, { cwd: resolveDir })).sort();

            const contents =
                globbedPaths.map((path, index) => `import * as __glob_${index} from "${path}";`).join("\n") +
                `\nexport default {\n` +
                globbedPaths.map((path, index) => `\t"${path}": __glob_${index},`).join("\n") +
                `\n};\n`;

            return {
                contents,
                resolveDir,
            };
        });
    },
};
