/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    IsAnchorLike,
    IsSelectable,
    customElement,
    html,
    nothing,
    property,
    styleMap,
    type PropertyValueMap,
} from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import { GlSidenav } from "./sidenav";
import sidenavItemStyles from "./sidenav-item.styles";

@customElement("gl-sidenav-item")
export class GlSidenavItem extends IsSelectable(IsAnchorLike(GlimmerElement)) {
    static override styles = [...GlimmerElement.styles, sidenavItemStyles];

    @property({ type: Boolean, reflect: true })
    open: boolean = false;

    @property({ type: String })
    icon: string | undefined;

    private get depth(): number {
        let depth = 0;
        let element = this.parentElement;
        while (element instanceof GlSidenavItem) {
            depth++;
            element = element.parentElement;
        }
        return depth;
    }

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
        const icon = this.icon ? html`<gl-icon>${this.icon}</gl-icon>` : nothing;
        const expander = this._hasChildren
            ? html`<gl-icon class="expander">${this.open ? "expand_less" : "expand_more"}</gl-icon>`
            : nothing;

        const anchor = this.renderAnchor({
            anchorContent: html`${icon}<slot></slot>${expander}`,
            fallbackHref: "#",
            click: (event) => this._handleClick(event),
        });

        const styles = { "--depth": this.depth };

        return html`
            <div style=${styleMap(styles)}>${anchor}</div>
            <slot name="descendant"></slot>
        `;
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
            this.open = !this.open;
        }
    }

    private _expandParents() {
        let el = this.parentElement;
        while (el) {
            if (el instanceof GlSidenavItem) {
                el.open = true;
            }
            if (el instanceof GlSidenav || el instanceof Document) {
                break;
            }
            el = el.parentElement;
        }
    }
}
