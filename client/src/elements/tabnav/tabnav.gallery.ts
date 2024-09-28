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
                    <gl-tabnav>
                        <gl-tabnav-item selected>Tab 1</gl-tabnav-item>
                        <gl-tabnav-item>Tab Two</gl-tabnav-item>
                        <gl-tabnav-item>Tab Three</gl-tabnav-item>
                        <gl-tabnav-item disabled>Disabled</gl-tabnav-item>
                        <gl-tabnav-item icon="info">Icon</gl-tabnav-item>
                    </gl-tabnav>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
