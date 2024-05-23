/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../../gallery";
import "./shell";

export default {
    default: {
        render() {
            return html`<gl-shell>
                <gl-activity-bar slot="activity-bar">
                    <gl-activity-bar-item icon="dataset" selected></gl-activity-bar-item>
                    <gl-activity-bar-item icon="favorite"></gl-activity-bar-item>
                    <gl-activity-bar-item disabled icon="extension"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="help"></gl-activity-bar-item>
                    <gl-activity-bar-item slot="end" icon="settings"></gl-activity-bar-item>
                </gl-activity-bar>
                <gl-status-bar slot="activity-bar">
                    <div>text item</div>
                    <div>text item</div>
                    <gl-button action variant="ghost"><gl-icon>info</gl-icon></gl-button>
                    <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>help</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>wifi</gl-icon></gl-button>
                </gl-status-bar>
            </gl-shell>`;
        },
    },
} satisfies GalleryEntries;
