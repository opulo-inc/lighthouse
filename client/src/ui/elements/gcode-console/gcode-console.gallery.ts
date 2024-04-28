/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "./gcode-console";

export default {
    example: {
        setup({ disposables, connection }) {
            disposables.add(
                connection.stub("machine.gcode", () => {
                    return {
                        result: "ok",
                    };
                }),
            );
        },
        render() {
            return html`<gl-gcode-console></gl-gcode-console>`;
        },
    },
} satisfies GalleryEntries;
