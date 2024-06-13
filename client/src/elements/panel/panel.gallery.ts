/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./panel";

export default {
    default: {
        render() {
            return html`
                <gl-stack>
                    <gl-panel>
                        <div slot="header">Panel</div>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel fit-content>
                        <div slot="header">Panel</div>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
