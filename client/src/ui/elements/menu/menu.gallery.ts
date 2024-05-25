/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./menu";
import type { GlMenu } from "./menu";

export default {
    "gl-menu": {
        render() {
            return html`
                <h3>Normal</h3>
                <gl-menu tabindex="0" @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                    <gl-menu-item value="1">Item 1</gl-menu-item>
                    <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                    <gl-menu-item value="3">Item 3</gl-menu-item>
                    <gl-menu-item value="4">Item 4</gl-menu-item>
                    <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                    <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">Link item</gl-menu-item>
                </gl-menu>
                <h3>w/ selected="4"</h3>
                <gl-menu tabindex="0" selected="4" @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                    <gl-menu-item value="1">Item 1</gl-menu-item>
                    <gl-menu-item value="2">Item 2</gl-menu-item>
                    <gl-menu-item value="3">Item 3</gl-menu-item>
                    <gl-menu-item value="4">Item 4</gl-menu-item>
                    <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                    <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">Link item</gl-menu-item>
                </gl-menu>
                <h3>w/ multiple</h3>
                <gl-menu
                    tabindex="0"
                    multiple
                    @change=${(e: Event) => console.log((e.target as GlMenu)?.selectedItems)}>
                    <gl-menu-item value="1">Item 1</gl-menu-item>
                    <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                    <gl-menu-item value="3">Item 3</gl-menu-item>
                    <gl-menu-item value="4" selected>Item 4</gl-menu-item>
                    <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                    <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">Link item</gl-menu-item>
                </gl-menu>
            `;
        },
    },
} satisfies GalleryEntries;
