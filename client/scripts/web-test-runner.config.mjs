/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { fileURLToPath } from "url";
import { defaultReporter, summaryReporter } from "@web/test-runner";
import { esbuildPlugin } from "@web/dev-server-esbuild";
import { importMapsPlugin } from "@web/dev-server-import-maps";
import { typescriptPaths } from "rollup-plugin-typescript-paths";
import { fromRollup } from "@web/dev-server-rollup";

// https://modern-web.dev/docs/test-runner/cli-and-configuration/

const tsconfig = fileURLToPath(new URL("../tsconfig.json", import.meta.url));

export default {
    files: "src/**/*.test.ts",
    nodeResolve: {
        exportConditions: ["development", "default", "module", "import"],
    },
    debugger: true,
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
