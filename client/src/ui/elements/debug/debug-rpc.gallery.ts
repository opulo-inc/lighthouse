/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./debug-rpc";

export default {
    default: {
        render() {
            return html`<gl-debug-rpc></gl-debug-rpc>`;
        },
        async afterRender({ disposables, connection }) {
            disposables.add(
                connection.stub("example", (params) => {
                    return {
                        result: params,
                    };
                }),
                connection.stub("causes-error", () => {
                    return {
                        error: {
                            code: -32600,
                            message: "Invalid request example!",
                        },
                    };
                }),
            );

            await connection.call("example", [1, 2, 3]);
            await connection.call("causes-error", { oh: "no" }).catch(() => {});
            connection.notify({
                method: "event.heartbeat",
                params: { ts: 1234 },
            });
        },
    },
} satisfies GalleryEntries;
