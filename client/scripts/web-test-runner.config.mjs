/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { esbuildPlugin } from "@web/dev-server-esbuild";
import { importMapsPlugin } from "@web/dev-server-import-maps";
import { fromRollup } from "@web/dev-server-rollup";
import { chromeLauncher, defaultReporter, summaryReporter } from "@web/test-runner";
import { globbySync } from "globby";
import { typescriptPaths } from "rollup-plugin-typescript-paths";
import { fileURLToPath } from "url";

// https://modern-web.dev/docs/test-runner/cli-and-configuration/

const tsconfig = fileURLToPath(new URL("../tsconfig.json", import.meta.url));

/**
 * Creates named groups for each test file and each directory containing test files, making it easier to run a subset
 * of tests.
 *
 * For example, a test located at `src/common/yrsa/store.test.ts` could be run using:
 *
 * @example
 * ```shell
 * # Runs src/common/yrsa/store.test.ts
 * npm run tests -- --group common/yrsa/store
 *
 * # Runs all tests under src/common/yrsa
 * npm run tests -- --group common/yrsa
 *
 * # Runs all tests src/common
 * npm run tests -- --group common
 * ```
 */
function createTestGroups() {
    const singleFileGroups = globbySync("src/**/*.test.ts").map((path) => {
        const groupName = path.match(/^.*src\/(?<groupName>.*)\.test\.ts/).groups.groupName;
        return {
            name: groupName,
            files: path,
        };
    });

    const directoryGroups = new Map();
    for (const group of singleFileGroups) {
        const { name, files } = group;
        if (!name.includes("/")) {
            continue;
        }
        const parts = name.split("/").slice(0, -1);
        let groupName = null;
        for (const part of parts) {
            groupName = groupName ? [groupName, part].join("/") : part;
            let dst = directoryGroups.get(groupName) ?? { name: groupName, files: [] };
            dst.files.push(files);
            directoryGroups.set(groupName, dst);
        }
    }
    const filteredDirectoryGroups = directoryGroups
        .values()
        .map((group) => {
            return group.files.length > 1 ? group : null;
        })
        .filter((v) => v !== null);

    const groups = [...singleFileGroups, ...filteredDirectoryGroups];
    return groups;
}

// @ts-check
/** @type {import('@web/test-runner').TestRunnerConfig} */
export default {
    groups: createTestGroups(),
    nodeResolve: {
        exportConditions: ["development", "default", "module", "import"],
    },
    plugins: [
        importMapsPlugin({
            inject: {
                importMap: {
                    imports: {
                        "mock-socket": "./node_modules/mock-socket/dist/mock-socket.es.mjs",
                    },
                },
            },
        }),
        /* This allows web-dev-server to work with tsconfig's paths, which allows us to use
           import aliases (@glimmer/base) */
        fromRollup(typescriptPaths)({
            tsConfigPath: tsconfig,
            absolute: false,
            preserveExtensions: true,
            transform(path) {
                return path.startsWith("/") ? path : "/" + path;
            },
        }),
        /* This mocks the gallery-entries.generated file. */
        {
            name: "gallery-entries.generated",
            serve: (context) => {
                if (context.path.endsWith("gallery-entries.generated")) {
                    return { body: `export default [];`, type: "js" };
                }
            },
        },
        esbuildPlugin({
            ts: true,
            tsconfig: tsconfig,
            define: {
                DEBUG: "true",
            },
            loaders: {
                ".js": "ts",
                ".css": "text",
            },
        }),
    ],
    reporters: [defaultReporter({ reportTestResults: true, reportTestProgress: true }), summaryReporter()],
    testFramework: {
        config: {
            ui: "tdd",
        },
    },
    browsers: [
        chromeLauncher({
            // Work around https://github.com/modernweb-dev/web/issues/2520
            createPage: async ({ context, config }) => {
                return (await context.browser().createBrowserContext()).newPage();
            },
        }),
    ],
    testRunnerHtml: (testFramework) =>
        `<html>
            <body>
                <script>
                    /* Silence Lit's dev mode warning. We *want* Lit to be in dev mode during tests */
                    const c = 'Lit is in dev mode. Not recommended for production! See https://lit.dev/msg/dev-mode for more information.';
                    window.litIssuedWarnings = new Set();
                    litIssuedWarnings.add(c);
                </script>
                <script type="module" src="${testFramework}"></script>
            </body>
        </html>`,
};
