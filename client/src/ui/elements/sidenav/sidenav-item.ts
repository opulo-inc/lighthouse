/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { IsAnchorLike, IsSelectable, customElement, html, property, type PropertyValueMap } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import { GlSidenav } from "./sidenav";
import sidenavItemStyles from "./sidenav-item.styles";

@customElement("gl-sidenav-item")
export class GlSidenavItem extends IsSelectable(IsAnchorLike(GlimmerElement)) {
    static override styles = [...GlimmerElement.styles, sidenavItemStyles];

    @property({ type: Boolean, reflect: true })
    expanded: boolean = false;

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menuitem");
    }

    protected override updated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        super.updated(_changedProperties);
        if (!this.hasAttribute("slot")) {
            this.slot = "descendant";
        }

        if (_changedProperties.has("selected") && this.selected) {
            this._expandParents();
        }
    }

    override render() {
        return html`${this.renderAnchor({
                fallbackHref: "#",
                click: (event) => this._handleClick(event),
            })} <slot name="descendant"></slot>`;
    }

    private get _hasChildren() {
        return !!this.querySelector("gl-sidenav-item");
    }

    private _handleClick(event: MouseEvent) {
        if (this.disabled) {
            event.preventDefault();
            event.stopPropagation();
            return;
        }
        if (this._hasChildren) {
            event.preventDefault();
            event.stopPropagation();
            this.expanded = !this.expanded;
        }
    }

    private _expandParents() {
        let el = this.parentElement;
        while (el) {
            if (el instanceof GlSidenavItem) {
                el.expanded = true;
            }
            if (el instanceof GlSidenav || el instanceof Document) {
                break;
            }
            el = el.parentElement;
        }
    }
}
