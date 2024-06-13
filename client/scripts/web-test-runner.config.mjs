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

// @ts-check
/** @type {import('@web/test-runner').TestRunnerConfig} */
export default {
    // Create a named group for every test file to enable running single tests. If a test file is `split-panel.test.ts`
    // then you can run `npm run test -- --group split-panel` to run only that component's tests.
    groups: globbySync("src/**/*.test.ts").map((path) => {
        const groupName = path.match(/^.*\/(?<fileName>.*)\.test\.ts/).groups.fileName;
        return {
            name: groupName,
            files: path,
        };
    }),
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
