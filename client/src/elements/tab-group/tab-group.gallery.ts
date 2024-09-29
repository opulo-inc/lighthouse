/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../tabnav";
import "./tab-group";

export default {
    default: {
        render({ host }) {
            return html`
                <gl-stack>
                    <gl-tab-group>
                        <gl-tabnav>
                            <gl-tabnav-item value="one" selected>Tab 1</gl-tabnav-item>
                            <gl-tabnav-item value="two">Tab Two</gl-tabnav-item>
                            <gl-tabnav-item value="three">Tab Three</gl-tabnav-item>
                        </gl-tabnav>
                        <gl-tab-panel name="one">Tab one content</gl-tab-panel>
                        <gl-tab-panel name="two">Tab two content</gl-tab-panel>
                        <gl-tab-panel name="three">Tab three content</gl-tab-panel>
                    </gl-tab-group>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
