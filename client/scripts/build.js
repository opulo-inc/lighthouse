/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import fs from "node:fs";
import { bundle } from "./bundle.js";

let { options, context } = await bundle(true, {});

console.log(`Building to ${options.outfile}`);
let result = await context.rebuild();

console.log(`Build complete!`);

if (result.warnings) {
    console.log(`${result.warnings.length} warnings`);
    for (const msg of result.warnings) {
        console.log("- ", msg);
    }
}

if (result.errors) {
    console.log(`${result.errors.length} errors`);
    for (const msg of result.errors) {
        console.log("- ", msg);
    }
}

console.log();

context.dispose();
