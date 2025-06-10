/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { bundle } from "./bundle.ts";

let { options, context } = await bundle(false);

await context.watch();

let { hosts, port } = await context.serve({
    servedir: "./dist",
});

const urls = hosts.map((host) => `- http://${host}:${port}`);

console.log(`\
Watching and building to ${options.outdir}

Serving at:
${urls.join("\n")}
`);
