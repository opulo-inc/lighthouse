/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../layout";
import "../miniscroll";
import "../popover";
import "./dropdown-menu";
import "./menu";
import type { GlMenu } from "./menu";

export default {
    "gl-menu": {
        render() {
            return html`
                <gl-columns>
                    <div>
                        <h3>Normal</h3>
                        <gl-menu tabindex="0" @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                            <gl-menu-item value="1">Item 1</gl-menu-item>
                            <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                            <gl-menu-item value="3">Item 3</gl-menu-item>
                            <gl-menu-item value="4">Item 4</gl-menu-item>
                            <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                            <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">
                                Link item
                            </gl-menu-item>
                        </gl-menu>
                    </div>
                    <div>
                        <h3>w/ selected="4"</h3>
                        <gl-menu
                            tabindex="0"
                            selected="4"
                            @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                            <gl-menu-item value="1">Item 1</gl-menu-item>
                            <gl-menu-item value="2">Item 2</gl-menu-item>
                            <gl-menu-item value="3">Item 3</gl-menu-item>
                            <gl-menu-item value="4">Item 4</gl-menu-item>
                            <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                            <gl-menu-item value="6" href="https://wikipedia.org" target="_blank"
                                >Link item</gl-menu-item
                            >
                        </gl-menu>
                    </div>
                    <div>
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
                            <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">
                                Link item
                            </gl-menu-item>
                        </gl-menu>
                    </div>
                    <div>
                        <h3>Dropdown</h3>
                        <gl-button-group>
                            <gl-button>Main button</gl-button>
                            <gl-dropdown-menu>
                                <gl-menu @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                                    <gl-menu-item value="1">Item 1</gl-menu-item>
                                    <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                                    <gl-menu-item value="3">Item 3</gl-menu-item>
                                    <gl-menu-item value="4">Item 4</gl-menu-item>
                                    <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                                    <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">
                                        Link item
                                    </gl-menu-item>
                                    <gl-menu-item value="4">
                                        Submenu
                                        <gl-menu>
                                            <gl-menu-item value="7">Item 7</gl-menu-item>
                                            <gl-menu-item value="8">Item 8</gl-menu-item>
                                            <gl-menu-item value="9">Item 9</gl-menu-item>
                                        </gl-menu>
                                    </gl-menu-item>
                                    <gl-menu-item>
                                        Submenu 2
                                        <gl-menu>
                                            <gl-menu-item value="10">Item 10</gl-menu-item>
                                            <gl-menu-item value="11">Item 11</gl-menu-item>
                                            <gl-menu-item value="12">Item 12</gl-menu-item>
                                        </gl-menu>
                                    </gl-menu-item>
                                    <gl-menu-item value="13">Item 13</gl-menu-item>
                                    <gl-menu-item value="14">Item 14</gl-menu-item>
                                    <gl-menu-item value="15">Item 15</gl-menu-item>
                                </gl-menu>
                            </gl-dropdown-menu>
                        </gl-button-group>
                    </div>
                </gl-columns>
                <gl-columns>
                    <div>
                        <h3>Nested</h3>
                        <gl-menu tabindex="0" @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                            <gl-menu-item value="1">Item 1</gl-menu-item>
                            <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                            <gl-menu-item value="3">Item 3</gl-menu-item>
                            <gl-menu-item value="4">
                                Item 4
                                <gl-menu>
                                    <gl-menu-item>Subitem 1</gl-menu-item>
                                    <gl-menu-item>Subitem 2</gl-menu-item>
                                    <gl-menu-item>Subitem 3</gl-menu-item>
                                </gl-menu>
                            </gl-menu-item>
                            <gl-menu-item value="5">Item 5</gl-menu-item>
                        </gl-menu>
                    </div>
                    <div>
                        <h3>Fancy items</h3>
                        <gl-menu tabindex="0" @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                            <gl-menu-item>
                                <strong>Strong!</strong>
                                <code>code</code>
                            </gl-menu-item>
                            <gl-menu-item>
                                <strong>PnP Top Camera: PnP Top Camera</strong>
                                <code>/dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0</code>
                            </gl-menu-item>
                            <gl-menu-item>
                                <gl-icon slot="icon">info</gl-icon>
                                <strong>PnP Top Camera: PnP Top Camera</strong>
                                <code>/dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0</code>
                            </gl-menu-item>
                            <gl-menu-item>
                                <gl-badge pill slot="icon"><gl-icon>info</gl-icon></gl-badge>
                                <strong>PnP Top Camera: PnP Top Camera</strong>
                                <code>/dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0</code>
                            </gl-menu-item>
                        </gl-menu>
                    </div>
                </gl-columns>
                <gl-columns>
                    <div>
                        <h3>Horizontal</h3>
                        <gl-menu
                            horizontal
                            tabindex="0"
                            @change=${(e: Event) => console.log((e.target as GlMenu)?.selected)}>
                            <gl-menu-item value="1">Item 1</gl-menu-item>
                            <gl-menu-item value="2" selected>Item 2</gl-menu-item>
                            <gl-menu-item value="3">Item 3</gl-menu-item>
                            <gl-menu-item value="4">Item 4</gl-menu-item>
                            <gl-menu-item value="5" disabled>Item 5 (disabled)</gl-menu-item>
                            <gl-menu-item value="6" href="https://wikipedia.org" target="_blank">
                                Link item
                            </gl-menu-item>
                        </gl-menu>
                    </div>
                </gl-columns>
            `;
        },
    },
} satisfies GalleryEntries;
