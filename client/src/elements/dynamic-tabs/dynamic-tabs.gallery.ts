/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { randomID } from "@glimmer/common/string";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./dynamic-tabs";
import type { TabCloseEvent } from "./dynamic-tabs.events";

const tabs = [
    { text: "Tab 1", value: randomID() },
    { text: "Tab 2", value: randomID(), modified: true },
];
let count = tabs.length;

export default {
    default: {
        render({ host }) {
            const _handleClose = (e: TabCloseEvent) => {
                tabs.splice(
                    tabs.findIndex((t) => t.value == e.tab.value),
                    1,
                );
                host.requestUpdate();
            };

            const _handleClick = () => {
                const tab = { text: `Tab ${count + 1}`, value: randomID() };
                tabs.push(tab);
                count++;
                host.requestUpdate();
            };

            const renderedTabs = tabs.map(
                (t) => html`<gl-dynamic-tab value=${t.value} ?modified=${t.modified}>${t.text}</gl-dynamic-tab>`,
            );

            return html`
                <gl-stack>
                    <gl-dynamic-tabs @--tab-close=${_handleClose}>${renderedTabs}</gl-dynamic-tabs>
                    <gl-button @click=${_handleClick}>Add tab</gl-button>
                    <gl-dynamic-tabs>
                        <gl-dynamic-tab nobuttons>Tab 1</gl-dynamic-tab>
                        <gl-dynamic-tab nobuttons>Tab 2</gl-dynamic-tab>
                        <gl-dynamic-tab nobuttons>Tab 3</gl-dynamic-tab>
                    </gl-dynamic-tabs>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
