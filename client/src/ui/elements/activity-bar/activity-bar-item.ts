/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsSelectable, attribute, element, html } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import "../icon";
import styles from "./activity-bar-item.styles";

@element
export class GlActivityBarItem extends IsSelectable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    declare disabled: boolean;

    @attribute()
    override title: string = "";

    @attribute()
    icon: string = "question_mark";

    override connectedCallback(): void {
        super.connectedCallback();
        this.addEventListener("click", this._handleClick);
    }

    override disconnectedCallback(): void {
        this.removeEventListener("click", this._handleClick);
    }

    override render() {
        this.ariaLabel = this.title;
        return html`<gl-icon optical-size="48dp">${this.icon}</gl-icon>`;
    }

    private _handleClick = (e: MouseEvent) => {
        if (this.disabled) {
            e.stopPropagation();
            e.preventDefault();
        }
    };
}
