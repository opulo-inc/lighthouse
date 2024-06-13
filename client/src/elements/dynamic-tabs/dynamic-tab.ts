/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { IsSelectable, attribute, booleanAttribute, element, html } from "@glimmer/lit";
import styles from "./dynamic-tab.styles";

export class InternalTabCloseEvent extends Event {
    constructor(public readonly value: string) {
        super("--internal-tab-close", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

@element
export class GlDynamicTab extends IsSelectable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @booleanAttribute()
    modified: boolean = false;

    @attribute()
    icon: string | null = "description";

    override render() {
        return html`<gl-icon part="icon" emphasis="low" optical-size="s">${this.icon}</gl-icon>
            <div part="label"><slot></slot></div>
            <div part="buttons">
                <gl-button part="close-button" action variant="ghost" @click=${this._handleClose}>
                    <div class="icon-stack">
                        <gl-icon class="modified-icon" fill>circle</gl-icon>
                        <gl-icon class="close-icon">close</gl-icon>
                    </div>
                </gl-button>
            </div>`;
    }

    private _handleClose(e: MouseEvent) {
        e.preventDefault();
        e.stopPropagation();
        this.dispatchEvent(new InternalTabCloseEvent(this.value));
    }
}
