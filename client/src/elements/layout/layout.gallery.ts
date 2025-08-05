/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../icon/icon";
import "./center";
import "./columns";
import "./contain-aspect-ratio";
import "./list";
import "./stack";
import type { GlStack } from "./stack";

export default {
    "gl-stack": {
        render() {
            const boxes = html`<div class="box">1</div>
                <div class="box">2</div>
                <div class="box">3</div>`;
            const moarBoxes = html`<div class="box">1</div>
                <div class="box">2</div>
                <div class="box">3</div>
                <div class="box">4</div>
                <div class="box">5</div>
                <div class="box">6</div>`;

            const makeJustifyContent = (value: GlStack["justifyContent"]) =>
                html`<div>
                    <h4>${value}</h4>
                    <gl-stack justify-content="${value ?? ""}" horizontal class="border" style="width: 16rem">
                        ${boxes}
                    </gl-stack>
                </div>`;

            const makeAlignContent = (value: GlStack["alignContent"]) =>
                html`<div>
                    <h4>${value}</h4>
                    <gl-stack
                        wrap="wrap"
                        align-content="${value ?? ""}"
                        horizontal
                        class="border"
                        style="width: 11rem; height: 11rem;">
                        ${moarBoxes}
                    </gl-stack>
                </div>`;

            const makeAlignItems = (value: GlStack["alignItems"]) =>
                html`<div>
                    <h4>${value}</h4>
                    <gl-stack
                        align-items="${value ?? ""}"
                        horizontal
                        class="border"
                        style="width: 11rem; height: 11rem;">
                        ${boxes}
                    </gl-stack>
                </div>`;

            return html`
                <style>
                    .box {
                        background: rebeccapurple;
                        padding: 1rem;
                        color: white;
                        text-align: center;
                    }
                    .border {
                        border: 2px solid pink;
                    }
                </style>
                <gl-stack>
                    <h3>Plain</h3>
                    <gl-stack class="border">${boxes}</gl-stack>
                    <h3>Horizontal</h3>
                    <gl-stack horizontal class="border">${boxes}</gl-stack>
                    <h3>Reverse</h3>
                    <gl-stack reverse class="border">${boxes}</gl-stack>
                    <h3>Reverse horizontal</h3>
                    <gl-stack reverse horizontal class="border">${boxes}</gl-stack>
                    <h3>Spacing</h3>
                    <gl-stack spacing="0">
                        <gl-stack spacing="0" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="1" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="2" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="3" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="4" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="5" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="6" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="7" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="8" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="9" horizontal class="border">${boxes}</gl-stack>
                        <gl-stack spacing="10" horizontal class="border">${boxes}</gl-stack>
                    </gl-stack>
                    <h3>Justify content</h3>
                    <gl-stack horizontal>
                        <gl-stack spacing="0" grow="1">
                            ${makeJustifyContent("flex-start")} ${makeJustifyContent("start")}
                            ${makeJustifyContent("left")} ${makeJustifyContent("center")}
                            ${makeJustifyContent("space-around")}
                        </gl-stack>
                        <gl-stack spacing="0" grow="1">
                            ${makeJustifyContent("flex-end")} ${makeJustifyContent("end")}
                            ${makeJustifyContent("right")} ${makeJustifyContent("space-between")}
                            ${makeJustifyContent("space-evenly")}
                        </gl-stack>
                    </gl-stack>
                    <h3>Align content</h3>
                    <gl-stack wrap="wrap" horizontal>
                        ${makeAlignContent("flex-start")} ${makeAlignContent("flex-end")} ${makeAlignContent("center")}
                        ${makeAlignContent("space-between")} ${makeAlignContent("space-around")}
                        ${makeAlignContent("space-evenly")} ${makeAlignContent("stretch")} ${makeAlignContent("start")}
                        ${makeAlignContent("end")} ${makeAlignContent("baseline")}
                    </gl-stack>
                    <h3>Align items</h3>
                    <gl-stack wrap="wrap" horizontal>
                        ${makeAlignItems("stretch")} ${makeAlignItems("flex-start")} ${makeAlignItems("flex-end")}
                        ${makeAlignItems("center")} ${makeAlignItems("baseline")} ${makeAlignItems("start")}
                        ${makeAlignItems("end")} ${makeAlignItems("self-start")} ${makeAlignItems("self-end")}
                    </gl-stack>
                    <h3>Grow/shrink</h3>
                    <gl-stack horizontal>
                        <gl-stack width="100%" grow="1" class="box">grow=1</gl-stack>
                        <gl-stack width="100%" grow="2" class="box">grow=2</gl-stack>
                        <gl-stack width="100%" shrink="1" class="box">shrink=1</gl-stack>
                        <gl-stack width="100%" shrink="2" class="box">shrink=2</gl-stack>
                        <gl-stack width="100%" grow="2" shrink="2" class="box">grow=2 shrink=2</gl-stack>
                    </gl-stack>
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
                    <gl-list spacing="2" striped hoverable>
                        <gl-list-item>Item one</gl-list-item>
                        <gl-list-item>Item two</gl-list-item>
                        <gl-list-item>Item three</gl-list-item>
                        <gl-list-item>Item four</gl-list-item>
                        <gl-list-item>Item five</gl-list-item>
                        <gl-list-item>Item six</gl-list-item>
                    </gl-list>
                    <gl-list spacing="3" striped hoverable>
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
    "gl-contain-aspect-ratio": {
        render() {
            return html`
                <gl-stack>
                    <h3>Replaced element (img)</h3>
                    <p>
                        As you resize the container, the pink box should stay 1/1, while the image should maintain its
                        intrinsic aspect ratio.
                    </p>
                    <div
                        style="min-width: 50px; min-height: 50px; width: 480px; height: 480px; overflow: hidden; resize: both; padding: 2rem; border: 2px solid var(--color-cyan-800); border-radius: 6px;">
                        <gl-contain-aspect-ratio aspect-ratio="1/1" debug>
                            <img src="https://www.opulo.io/cdn/shop/files/v4-ortho-hero.png?v=1724515103" />
                        </gl-contain-aspect-ratio>
                    </div>
                    <h3>Non-replaced element (div)</h3>
                    <p>
                        As you resize the container, the pink box should stay 16/9, and the blue box should stay 1/1 at
                        with at most 50% of the width.
                    </p>
                    <div
                        style="min-width: 50px; min-height: 50px; width: 480px; height: 480px; overflow: hidden; resize: both; padding: 2rem; border: 1px solid orange;">
                        <gl-contain-aspect-ratio aspect-ratio="16/9" debug>
                            <div style="width: 50%; height: auto; aspect-ratio: 1; background: royalblue;"></div>
                        </gl-contain-aspect-ratio>
                    </div>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
