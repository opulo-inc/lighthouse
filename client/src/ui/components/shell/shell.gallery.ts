/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import "../../elements/dynamic-tabs";
import "../../elements/workbench";
import type { GalleryEntries } from "../../gallery";
import "./shell";

export default {
    default: {
        render() {
            return html`<gl-shell>
                <gl-title-bar slot="title-bar">
                    <div slot="title">Lighthouse</div>
                    <gl-button slot="start" action><gl-icon>arrow_back</gl-icon></gl-button>
                    <gl-button slot="start" action><gl-icon>arrow_forward</gl-icon></gl-button>
                    <gl-button slot="center" icon="search">search & actions</gl-button>
                    <div>text item</div>
                    <gl-button action variant="ghost"><gl-icon>info</gl-icon></gl-button>
                    <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>help</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>wifi</gl-icon></gl-button>
                </gl-title-bar>
                <gl-activity-bar slot="activity-bar">
                    <gl-activity-bar-item icon="dataset" selected></gl-activity-bar-item>
                    <gl-activity-bar-item icon="favorite"></gl-activity-bar-item>
                    <gl-activity-bar-item disabled icon="extension"></gl-activity-bar-item>
                    <gl-activity-bar-item icon="help"></gl-activity-bar-item>
                    <gl-activity-bar-item slot="end" icon="settings"></gl-activity-bar-item>
                </gl-activity-bar>
                <gl-status-bar slot="status-bar">
                    <div>text item</div>
                    <div>text item</div>
                    <gl-button action variant="ghost"><gl-icon>info</gl-icon></gl-button>
                    <gl-button slot="end" toggle variant="secondary"><gl-icon>emoji_objects</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>help</gl-icon></gl-button>
                    <gl-button slot="end" action variant="ghost"><gl-icon>wifi</gl-icon></gl-button>
                </gl-status-bar>
                <div slot="main">
                    <gl-workbench-header>
                        <gl-dynamic-tabs slot="tabs">
                            <gl-dynamic-tab>Item 1</gl-dynamic-tab>
                            <gl-dynamic-tab selected>Item 2</gl-dynamic-tab>
                            <gl-dynamic-tab modified>Item 3</gl-dynamic-tab>
                            <gl-dynamic-tab>Item 4 with long long title</gl-dynamic-tab>
                            <gl-dynamic-tab>Item 5</gl-dynamic-tab>
                        </gl-dynamic-tabs>
                        <gl-button slot="actions" action quiet trailing-icon="add">New</gl-button>
                        <gl-button slot="actions" action variant="secondary" icon="help"></gl-button>
                    </gl-workbench-header>
                </div>
            </gl-shell>`;
        },
    },
} satisfies GalleryEntries;
