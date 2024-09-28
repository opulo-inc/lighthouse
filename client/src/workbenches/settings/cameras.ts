/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement, GlTabnav } from "@glimmer/elements";
import { attribute, createRef, element, html, ref, RouteController, type Ref } from "@glimmer/lit";
import styles from "./cameras.styles";

import "./camera-controls";
import "./camera-preview";
import "./camera-settings";
import "./camera-status";

@element
export class GlSettingsWorkbenchCameras extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    public which!: string;

    private _router = new RouteController(this, {
        settings: {
            render: () =>
                html`<gl-settings-workbench-camera-settings
                    which="${this.which}"></gl-settings-workbench-camera-settings>`,
        },
        controls: {
            render: () =>
                html`<gl-settings-workbench-camera-controls
                    which="${this.which}"></gl-settings-workbench-camera-controls>`,
        },
    });

    override connectedCallback(): void {
        super.connectedCallback();
        if (!this._router.current) {
            void this._router.goto("controls");
        }
    }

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
                    <div part="nav">
                        <gl-tabnav ${ref(this._nav)} @change=${this._handleNavChange} selected="controls">
                            <gl-tabnav-item value="controls">Controls</gl-tabnav-item>
                            <gl-tabnav-item value="settings">Settings</gl-tabnav-item>
                        </gl-tabnav>
                    </div>
                    <div part="outlet">${this._router.outlet()}</div>
                </gl-stack>
            </gl-stack>
        `;
    }

    private _nav: Ref<GlTabnav> = createRef();

    private _handleNavChange() {
        const selected = this._nav.value?.selected;
        if (selected) {
            void this._router.goto(selected);
        }
    }
}
