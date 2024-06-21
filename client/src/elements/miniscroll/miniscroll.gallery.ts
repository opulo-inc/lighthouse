/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../layout";
import "./miniscroll";

export default {
    default: {
        render() {
            const box = (n: number) =>
                html`<div
                    style="min-width: 10rem; min-height: 10rem; display: grid; place-content: center; border: 2px solid pink; background: rebeccapurple;">
                    ${n}
                </div>`;

            function* boxes(count: number) {
                for (let n = 1; n <= count; n++) {
                    yield box(n);
                }
            }

            return html`
                <gl-stack>
                    <h3>Vertical</h3>
                    <gl-stack horizontal>
                        <gl-miniscroll style="width: fit-content; height: 50vh;">
                            <gl-stack> ${boxes(20)} </gl-stack>
                        </gl-miniscroll>
                        <gl-miniscroll shadow style="width: fit-content; height: 50vh;">
                            <gl-stack> ${boxes(20)} </gl-stack>
                        </gl-miniscroll>
                    </gl-stack>
                    <h3>Horizontal</h3>
                    <gl-miniscroll horizontal>
                        <gl-stack horizontal> ${boxes(20)} </gl-stack>
                    </gl-miniscroll>
                    <gl-miniscroll shadow horizontal>
                        <gl-stack horizontal> ${boxes(20)} </gl-stack>
                    </gl-miniscroll>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
