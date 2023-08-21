/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import fs from "node:fs";
import { bundle } from "./bundle.js";

let { options, context } = await bundle({
    outfile: "www/dist/glimmer.js",
    minify: true,
    metafile: true,
});

console.log(`Building to ${options.outfile}`);
let result = await context.rebuild();

console.log(`Build complete!`);
console.log(`${result.warnings.length} warnings`);
for (const msg of result.warnings) {
    console.log("- ", msg);
}
console.log(`${result.errors.length} errors`);
for (const msg of result.errors) {
    console.log("- ", msg);
}

console.log("Saving metafile to esbuild-meta.json");
fs.writeFileSync("esbuild-meta.json", JSON.stringify(result.metafile));

context.dispose();
