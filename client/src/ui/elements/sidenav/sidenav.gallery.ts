/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./sidenav";
import "./sidenav-divider";
import "./sidenav-header";
import "./sidenav-item";

export default {
    "gl-sidenav": {
        render() {
            return html`
                <gl-sidenav @click=${(e: MouseEvent) => e.preventDefault()}>
                    <gl-sidenav-item>Item 1</gl-sidenav-item>
                    <gl-sidenav-item>Item 2</gl-sidenav-item>
                    <gl-sidenav-item>Item 3</gl-sidenav-item>
                    <gl-sidenav-item open>
                        Submenu
                        <gl-sidenav-item>Item 4.1</gl-sidenav-item>
                        <gl-sidenav-item>Item 4.2</gl-sidenav-item>
                        <gl-sidenav-item open>
                            Subsubmenu z<gl-sidenav-item icon="skateboarding">Item 4.2.1</gl-sidenav-item>
                            <gl-sidenav-item icon="roller_skating">Item 4.2.1</gl-sidenav-item>
                        </gl-sidenav-item>
                    </gl-sidenav-item>
                    <gl-sidenav-item disabled>Item 5 (disabled)</gl-sidenav-item>
                    <gl-sidenav-item>Link item</gl-sidenav-item>
                    <gl-sidenav-header>Header</gl-sidenav-header>
                    <gl-sidenav-item>Item 1</gl-sidenav-item>
                    <gl-sidenav-item>Item 2</gl-sidenav-item>
                    <gl-sidenav-item>Item 3</gl-sidenav-item>
                    <gl-sidenav-divider></gl-sidenav-divider>
                    <gl-sidenav-item>Item 1</gl-sidenav-item>
                    <gl-sidenav-item>Item 2</gl-sidenav-item>
                    <gl-sidenav-item>Item 3</gl-sidenav-item>
                </gl-sidenav>
            `;
        },
    },
} satisfies GalleryEntries;
