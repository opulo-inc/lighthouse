/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

/**
 * This is a simple script that writes the combined design tokens into a standalone CSS
 * file so that other tools (specifically VSCode) can read them.
 *
 * This is needed since we define our design tokens in typescript and when compiled they
 * live inside of the <gl-theme> component. It's hard for tools to pluck that out of
 * the compiled code.
 */

import fs from "node:fs";
import { fileURLToPath } from "url";
import designTokensStyles from "../src/design-tokens/design-tokens.styles.ts";

const destination = fileURLToPath(new URL("../dist/design-tokens.css", import.meta.url));

const css = designTokensStyles.toString();
fs.writeFileSync(
    destination,
    `
    /* Note: this file is generated during the build process to help automated tools */
    ${css}
`,
);

console.log(`Design tokens written to ${destination}`);
