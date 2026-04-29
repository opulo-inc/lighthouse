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

import mkdir from "make-dir";
import fs from "node:fs/promises";
import { fileURLToPath } from "url";
import designTokensStyles from "../src/design-tokens/design-tokens.styles.ts";

const destinationDir = fileURLToPath(new URL("../dist", import.meta.url));
const destinationFile = `${destinationDir}/design-tokens.css`;

const css = designTokensStyles.toString();

await mkdir(destinationDir);

await fs.writeFile(
    destinationFile,
    `
    /* Note: this file is generated during the build process to help automated tools */
    ${css}
`,
);

console.log(`Design tokens written to ${destinationFile}`);
