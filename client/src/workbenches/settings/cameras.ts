/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, element, html } from "@glimmer/lit";
import styles from "./cameras.styles";

import "./camera-controls";
import "./camera-preview";
import "./camera-settings";
import "./camera-status";
import "./camera-transforms";

@element
export class GlSettingsWorkbenchCameras extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    public which!: string;

    override render() {
        return html`
            <gl-stack horizontal part="main" spacing="0">
                <gl-stack part="left" padding="3">
                    <h3>Preview</h3>
                    <gl-settings-workbench-camera-preview which="${this.which}"></gl-settings-workbench-camera-preview>

                    <h3>Status</h3>
                    <gl-settings-workbench-camera-status which="${this.which}"></gl-settings-workbench-camera-status>
                </gl-stack>
                <gl-stack part="right" padding="0" spacing="1" grow="1">
                    <gl-tab-group>
                        <gl-tabnav>
                            <gl-tabnav-item value="controls">Controls</gl-tabnav-item>
                            <gl-tabnav-item value="settings">Settings</gl-tabnav-item>
                            <gl-tabnav-item value="transforms">Transforms</gl-tabnav-item>
                        </gl-tabnav>
                        <gl-tab-panels part="panels">
                            <gl-tab-panel name="controls">
                                <gl-settings-workbench-camera-controls
                                    which="${this.which}"></gl-settings-workbench-camera-controls>
                            </gl-tab-panel>
                            <gl-tab-panel name="settings">
                                <gl-settings-workbench-camera-settings
                                    which="${this.which}"></gl-settings-workbench-camera-settings>
                            </gl-tab-panel>
                            <gl-tab-panel name="transforms">
                                <gl-settings-workbench-camera-transforms
                                    which="${this.which}"></gl-settings-workbench-camera-transforms>
                            </gl-tab-panel>
                        </gl-tab-panels>
                    </gl-tab-group>
                </gl-stack>
            </gl-stack>
        `;
    }
}
