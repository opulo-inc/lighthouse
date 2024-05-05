/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, customElement, html, property, queryAssignedElements, type PropertyValueMap } from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import menuStyles from "./menu.styles";

type SelectableElement = {
    selected: boolean;
    value: string;
} & HTMLElement;

@customElement("gl-menu")
export class GlMenu extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, menuStyles];

    @property({ type: Boolean })
    striped: boolean = false;

    @property({ type: Boolean })
    hoverable: boolean = false;

    @property({ type: String })
    spacing: "none" | "3xs" | "2xs" | "xs" | "s" | "m" | "l" | "xl" | "2xl" | "3xl" | "4xl" | "" = "";

    @property({ type: Boolean })
    multiple: boolean = false;

    @queryAssignedElements({ selector: "[role=menuitem]" })
    items!: SelectableElement[];

    @property({ attribute: false })
    get selectedItem(): SelectableElement | undefined {
        return this.items.find((e) => {
            return e.selected;
        });
    }
    set selectedItem(item: SelectableElement | undefined) {
        for (const e of this.items) {
            e.selected = e == item;
        }
    }

    @property({ attribute: false })
    get selectedItems(): SelectableElement[] {
        return this.items.filter((e) => {
            return e.selected;
        });
    }
    set selectedItems(items: SelectableElement[]) {
        for (const e of this.items) {
            e.selected = items.includes(e);
        }
    }

    @property({ attribute: true, reflect: false })
    get selected(): string {
        return this.selectedItem?.value ?? "";
    }
    set selected(value: string) {
        this.selectedItem = this.items.find((e) => e.value == value);
    }

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menu");
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any>): void {
        // Apply the selected attribute after the first render since the items
        // won't be part of the DOM until after the render.
        const selectedAttr = this.getAttribute("selected") ?? "";
        if (selectedAttr) {
            this.selected = selectedAttr;
        }
    }

    private _handleClick(e: MouseEvent) {
        const target = e.composedPath().find((e) => {
            return ((e as HTMLElement).getAttribute?.("role") ?? "") === "menuitem";
        });

        if (!target) {
            return;
        }

        const item = target as SelectableElement;

        if (!this.multiple) {
            this.selectedItem = item;
        } else {
            item.selected = !item.selected;
        }

        this.dispatchEvent(
            new Event("change", {
                cancelable: true,
                bubbles: true,
                composed: true,
            }),
        );
    }

    override render() {
        return html`<slot @click=${this._handleClick}></slot>`;
    }
}

@customElement("gl-menu-item")
export class GlMenuItem extends GlimmerElement {
    static override styles = [
        css`
            :host {
                display: block;
                padding-inline: var(--spacing);
                padding-block: var(--spacing);
                user-select: none;
            }

            :host(:not([disabled]):hover) {
                cursor: pointer;
                color: red;
            }
            :host([selected]) {
                color: cyan;
            }
        `,
    ];

    @property({ type: Boolean, reflect: true })
    disabled: boolean = false;

    @property({ type: Boolean, reflect: true })
    selected: boolean = false;

    @property({ type: String })
    href: string | undefined = undefined;

    @property({ type: String })
    target: string | undefined = undefined;

    @property({ type: String })
    public value: string = "";

    private _anchor: HTMLAnchorElement | null = null;
    private get anchor() {
        if (!this.href) {
            return null;
        }
        if (!this._anchor) {
            this._anchor = document.createElement("a");
        }
        // Always update attributes just in case ours have changed.
        this._anchor.href = this.href;
        this._anchor.target = this.target ?? "";
        return this._anchor;
    }

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menuitem");
        this.addEventListener("click", this._handleClick);
    }

    override disconnectedCallback(): void {
        super.disconnectedCallback();
        this.removeEventListener("click", this._handleClick);
    }

    private _handleClick = (e: Event) => {
        if (this.disabled) {
            e.stopImmediatePropagation();
            e.preventDefault();
            return;
        }
        const anchor = this.anchor;
        if (anchor) {
            anchor.click();
        }
    };

    override render() {
        return html`<slot></slot>`;
    }
}
