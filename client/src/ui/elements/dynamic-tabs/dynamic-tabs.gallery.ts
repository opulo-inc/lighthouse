/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "./dynamic-tabs";
import type { GlDynamicTabs } from "./dynamic-tabs";

export default {
    default: {
        render({ host }) {
            const _handleClick = () => {
                const tablist = host.renderRoot.querySelector<GlDynamicTabs>("gl-dynamic-tabs");
                if (!tablist) {
                    return;
                }
                tablist.tabs = [...tablist.tabs, { value: `Tab ${tablist.tabs.length + 1}` }];
            };

            const tabs = [{ value: "Tab 1" }, { value: "Tab 2", modified: true }];

            return html`
                <gl-stack>
                    <gl-dynamic-tabs .tabs=${tabs}></gl-dynamic-tabs>
                    <gl-button @click=${_handleClick}>Add tab</gl-button>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
