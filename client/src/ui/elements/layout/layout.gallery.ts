/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "lit";
import type { GalleryEntries } from "../element-gallery/types";
import "../icon/icon";
import "./center";
import "./columns";
import "./stack";

export default {
    "gl-stack": {
        render() {
            return html`
                <gl-stack style="border: 2px solid pink">
                    <div style="border: 2px solid orange; padding: 4rem;"></div>
                    <div style="border: 2px solid orange; padding: 4rem;"></div>
                    <gl-stack spacing="2xs">
                        <div style="border: 2px solid green; padding: 4rem;"></div>
                        <div style="border: 2px solid green; padding: 4rem;"></div>
                        <div style="border: 2px solid green; padding: 4rem;"></div>
                    </gl-stack>
                    <div style="border: 2px solid orange; padding: 4rem;"></div>
                    <div style="border: 2px solid orange; padding: 1rem;">
                        <gl-stack horizontal>
                            <div style="border: 2px solid cyan; padding: 4rem;"></div>
                            <div style="border: 2px solid cyan; padding: 4rem;"></div>
                            <div style="border: 2px solid cyan; padding: 4rem;"></div>
                        </gl-stack>
                    </div>
                </gl-stack>
            `;
        },
    },
    "gl-columns": {
        render() {
            return html`
                <gl-stack>
                    <gl-columns style="border: 2px solid pink">
                        <div style="border: 2px solid orange; padding: 4rem; text-align: center;">1</div>
                        <div style="border: 2px solid orange; padding: 4rem; text-align: center;">2</div>
                        <div style="border: 2px solid orange; padding: 4rem; text-align: center;">3</div>
                        <div style="border: 2px solid orange; padding: 4rem; text-align: center;">4</div>
                    </gl-columns>
                    <gl-columns style="border: 2px solid pink" min-column-width="300px">
                        <div style="border: 2px solid green; padding: 4rem; text-align: center;">1</div>
                        <div style="border: 2px solid green; padding: 4rem; text-align: center;">2</div>
                        <div style="border: 2px solid green; padding: 4rem; text-align: center;">3</div>
                        <div style="border: 2px solid green; padding: 4rem; text-align: center;">4</div>
                    </gl-columns>
                </gl-stack>
            `;
        },
    },
    "gl-center": {
        render() {
            return html`
                <gl-center grow style="border: 2px solid pink">
                    <div style="border: 2px solid orange; padding: 4rem;">Hello</div>
                </gl-center>
            `;
        },
    },
} satisfies GalleryEntries;
