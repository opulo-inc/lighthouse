/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { element, html, nothing, SlotPresenceController } from "@glimmer/lit";

import styles from "./flight-layout.styles";

@element
export class DfFlightLayout extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    private _slots = new SlotPresenceController(this, "sidebar");

    protected override render() {
        const hasContent = this._slots.has();
        const hasSidebar = this._slots.has("sidebar");

        return html`
            <gl-panel part="container">
                <gl-stack part="body" horizontal spacing="0">
                    <div part="main">
                        ${
                            hasContent
                                ? html`<gl-stack part="content" spacing="5">
                                      <slot>placeholder</slot>
                                  </gl-stack>`
                                : nothing
                        }
                        <div part="camera">
                            <slot name="camera"></slot>
                        </div>
                    </div>
                    <gl-stack part="sidebar" spacing="3" ?hidden=${!hasSidebar}>
                        <slot name="sidebar"></slot>
                    </gl-stack>
                </gl-stack>
                <gl-stack part="footer" slot="footer" horizontal justify-content="space-between">
                    <gl-button-group align="left">
                        <slot name="left"></slot>
                    </gl-button-group>
                    <gl-button-group align="right">
                        <slot name="right"></slot>
                    </gl-button-group>
                </gl-stack>
            </gl-panel>
        </main>`;
    }
}
