/*
    Copyright (c) 2023 Opulo, Inc
    Published under the Mozilla Public License
    Full text available at: https://www.mozilla.org/en-US/MPL/
*/

import { fileURLToPath } from "url";
import { defaultReporter, summaryReporter } from "@web/test-runner";
import { esbuildPlugin } from "@web/dev-server-esbuild";
import { importMapsPlugin } from "@web/dev-server-import-maps";

// https://modern-web.dev/docs/test-runner/cli-and-configuration/

export default {
    files: "tests/**/*.test.ts",
    nodeResolve: {
        exportConditions: ["production", "default"],
    },
    debugger: true,
    plugins: [
        importMapsPlugin({
            inject: {
                importMap: {
                    imports: {
                        "mock-socket":
                            "./node_modules/mock-socket/dist/mock-socket.es.mjs",
                    },
                },
            },
        }),
        esbuildPlugin({
            ts: true,
            tsconfig: fileURLToPath(
                new URL("../tsconfig.json", import.meta.url),
            ),
            define: {
                DEBUG: "true",
            },
            loaders: {
                ".js": "ts",
                ".css": "text",
            },
        }),
    ],
    reporters: [
        defaultReporter({ reportTestResults: true, reportTestProgress: true }),
        summaryReporter(),
    ],
    testFramework: {
        config: {
            ui: "tdd",
        },
    },
};
