/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements";
import { attribute, css, element, html, nothing, SlotPresenceController } from "@glimmer/lit";

import styles from "./step-layout.styles";

export const baseStepStyles = css`
    :host {
        height: 100%;
        width: 100%;
        overflow: hidden;
    }
`;

@element
export class DfStepLayout extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute()
    override title: string = "";

    @attribute()
    icon: string = "checklist";

    private _slots = new SlotPresenceController(this, "sidebar");

    protected override render() {
        const { title, icon } = this;
        const hasSidebar = this._slots.has("sidebar");

        return html`
            <gl-panel part="container">
                ${title ? html`<slot name="title" slot="title">${title}</slot><gl-icon slot="icon">${icon}</gl-icon>` : nothing}
                <gl-stack part="body" horizontal spacing="0">
                    <div part="main">
                        <gl-stack part="content" spacing="5">
                            <slot></slot>
                        </gl-stack>
                        <div part="camera">
                            <slot name="camera"></slot>
                        </div>
                        <slot name="bottom"></slot>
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
