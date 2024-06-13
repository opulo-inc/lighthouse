/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import esbuild from "esbuild";
import { readFile } from "node:fs/promises";

/**
 * Minifies .css files imported through the file loader.
 */
export const CSSMinifyPlugin = {
    name: "CSSMinifyPlugin",
    setup(build) {
        const options = build.initialOptions;

        build.onLoad({ filter: /\.css$/ }, async (args) => {
            console.log("css file used", args.path);
            let output = await readFile(args.path);
            let sourcemap = "";
            const { code, map } = await esbuild.transform(output, {
                loader: "css",
                minify: options.minify,
                sourcemap: options.sourcemap,
                sourcefile: args.path,
            });
            if (options.sourcemap) {
                sourcemap = toSourceMapURL(map);
            }

            output = sanitize(code);
            return `import { css } from '${this.specifier}';
        export const styles = css\`${output}\`;
        export default styles;${sourcemap}`;
        });
    },
};

function sanitize(input) {
    return input.replace(/(\$\{|`)/g, "\\$1");
}

function toSourceMapURL(map) {
    return "\n" + `//# sourceMappingURL=data:application/json;base64,${Buffer.from(map).toString("base64")}`;
}
