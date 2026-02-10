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
                    <h3>Basic</h3>
                    <gl-panel title="Panel">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <h3>Footer & title slot</h3>
                    <gl-panel>
                        <div slot="title">Panel</div>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button>Ok</gl-button>
                        </gl-button-group>
                    </gl-panel>
                    <h3>Icon</h3>
                    <gl-panel icon="error" title="Panel">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel title="Panel">
                        <gl-icon slot="icon" spin></gl-icon>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <h3>Actions</h3>
                    <gl-panel>
                        <div slot="title">Panel</div>
                        <gl-badge slot="actions">cool</gl-badge>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel>
                        <div slot="title">Panel</div>
                        <gl-button slot="actions" action icon="bolt"></gl-button>
                        <gl-button slot="actions" action icon="more_horiz"></gl-button>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel>
                        <div slot="title">Panel</div>
                        <gl-badge slot="actions">cool</gl-badge>
                        <gl-button slot="actions" action icon="bolt"></gl-button>
                        <gl-button slot="actions" action icon="more_horiz"></gl-button>
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <h3>Variants</h3>
                    <gl-panel variant="primary" title="Primary">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel variant="secondary" title="Secondary">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel variant="accent" title="Accent">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel variant="danger" title="Danger">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                    <gl-panel variant="success" title="Success">
                        <div>Beyond the shadow you settle for there is a miracle Illuminated</div>
                    </gl-panel>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
