/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "../layout";
import "./activity-bar";
import "./activity-bar-item";

export default {
    default: {
        render() {
            return html`<gl-stack horizontal style="height: 100%">
                <gl-activity-bar>
                    <gl-activity-bar-item icon="dataset" selected></gl-activity-bar-item>
                    <gl-activity-bar-item icon="favorite"></gl-activity-bar-item>
                    <gl-activity-bar-item disabled icon="extension"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="help"></gl-activity-bar-item>
                    <gl-activity-bar-item slot="end" icon="settings"></gl-activity-bar-item>
                </gl-activity-bar>
                <gl-activity-bar style="height: 50%">
                    <gl-activity-bar-item icon="dataset" selected></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_0"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_1"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_2"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_3"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_4"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_5"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_6"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_7"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_8"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="counter_9"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="help"></gl-activity-bar-item>
                    <gl-activity-bar-item slot="end" icon="settings"></gl-activity-bar-item>
                </gl-activity-bar>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
