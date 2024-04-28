/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "../icon/icon";
import "./center";
import "./columns";
import "./list";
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
    "gl-list": {
        render() {
            return html`
                <gl-stack>
                    <gl-list>
                        <gl-list-item style="border: 1px solid cyan;">Item one</gl-list-item>
                        <gl-list-item style="border: 1px solid cyan;">Item two</gl-list-item>
                        <gl-list-item style="border: 1px solid cyan;">Item three</gl-list-item>
                        <gl-list-item style="border: 1px solid cyan;">Item four</gl-list-item>
                        <gl-list-item style="border: 1px solid cyan;">Item five</gl-list-item>
                        <gl-list-item style="border: 1px solid cyan;">Item six</gl-list-item>
                    </gl-list>
                    <gl-list spacing="2xs" striped hoverable>
                        <gl-list-item>Item one</gl-list-item>
                        <gl-list-item>Item two</gl-list-item>
                        <gl-list-item>Item three</gl-list-item>
                        <gl-list-item>Item four</gl-list-item>
                        <gl-list-item>Item five</gl-list-item>
                        <gl-list-item>Item six</gl-list-item>
                    </gl-list>
                    <gl-list spacing="xs" striped hoverable>
                        <gl-list-item>Item one</gl-list-item>
                        <gl-list-item>Item two</gl-list-item>
                        <gl-list-item>Item three</gl-list-item>
                        <gl-list-item>
                            <gl-list striped hoverable>
                                <gl-list-item>Item four</gl-list-item>
                                <gl-list-item>Item five</gl-list-item>
                                <gl-list-item>
                                    <gl-list striped hoverable>
                                        <gl-list-item>Item six</gl-list-item>
                                        <gl-list-item>Item seven</gl-list-item>
                                        <gl-list-item>Item eight</gl-list-item>
                                        <gl-list-item>Item nine</gl-list-item>
                                    </gl-list>
                                </gl-list-item>
                            </gl-list>
                        </gl-list-item>
                        <gl-list-item>Item ten</gl-list-item>
                    </gl-list>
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
