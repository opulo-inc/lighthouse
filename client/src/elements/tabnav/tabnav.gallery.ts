/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./tabnav";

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
                            <gl-tabnav-item value="disabled" disabled>Disabled</gl-tabnav-item>
                            <gl-tabnav-item value="info" icon="info">Icon</gl-tabnav-item>
                        </gl-tabnav>
                        <gl-tab-panels>
                            <gl-tab-panel name="one">one</gl-tab-panel>
                            <gl-tab-panel name="two">two</gl-tab-panel>
                            <gl-tab-panel name="three">three</gl-tab-panel>
                            <gl-tab-panel name="info">info</gl-tab-panel>
                        </gl-tab-panels>
                    </gl-tab-group>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
