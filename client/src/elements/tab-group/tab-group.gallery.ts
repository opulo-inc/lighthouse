/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./tab-group";

export default {
    default: {
        render({ host }) {
            return html`
                <gl-stack>
                    <gl-tab-group>
                        <gl-tab-list>
                            <gl-tab value="one">Tab 1</gl-tab>
                            <gl-tab value="two">Tab 2</gl-tab>
                            <gl-tab value="three">Tab 3</gl-tab>
                        </gl-tab-list>
                        <gl-tab-panel name="one">Tab one content</gl-tab-panel>
                        <gl-tab-panel name="two">Tab two content</gl-tab-panel>
                        <gl-tab-panel name="three">Tab three content</gl-tab-panel>
                    </gl-tab-group>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
