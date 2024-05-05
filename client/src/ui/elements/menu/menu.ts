/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    LitElement,
    css,
    customElement,
    html,
    property,
    type PropertyValueMap,
    type ReactiveController,
    type ReactiveControllerHost,
} from "@glimmer/base/lit";
import { GlimmerElement } from "@glimmer/ui/internals";
import menuStyles from "./menu.styles";

type SelectableElement = {
    selected: boolean;
    value: string;
} & HTMLElement;

export class SelectionController implements ReactiveController {
    private _selectionApplied = false;

    constructor(private readonly _host: ReactiveControllerHost & LitElement) {
        _host.addController(this);
    }

    hostConnected() {
        if (!this._host.hasAttribute("role")) {
            this._host.setAttribute("role", "menu");
        }
        this._host.addEventListener("click", this._handleHostClick);
        this._selectionApplied = false;
    }

    hostDisconnected() {
        this._host.removeEventListener("click", this._handleHostClick);
    }

    hostUpdated(): void {
        if (!this._selectionApplied) {
            this._selectionApplied = true;
            this.applySelectedAttribute();
        }
    }

    get multiple() {
        return this._host.hasAttribute("multiple");
    }

    get items(): SelectableElement[] {
        const slot = this._host.renderRoot?.querySelector("slot");
        const elements = slot?.assignedElements() ?? [];
        const filtered = elements.filter((node) => node.matches("[role=menuitem]"));
        return filtered as SelectableElement[];
    }

    get selected(): string {
        return this.selectedItem?.value ?? "";
    }
    set selected(value: string) {
        this.selectedItem = this.items.find((e) => e.value == value);
    }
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

    private applySelectedAttribute() {
        const attrValue = this._host.getAttribute("selected");
        if (attrValue) {
            this.selected = attrValue;
        }
    }

    private _handleHostClick = (e: MouseEvent) => {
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

        this._host.dispatchEvent(
            new Event("change", {
                cancelable: true,
                bubbles: true,
                composed: true,
            }),
        );
    };
}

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

    private _selection = new SelectionController(this);

    public get items() {
        return this._selection.items;
    }

    @property({ attribute: false })
    get selectedItem(): SelectableElement | undefined {
        return this._selection.selectedItem;
    }
    set selectedItem(item: SelectableElement | undefined) {
        this._selection.selectedItem = item;
    }

    @property({ attribute: false })
    get selectedItems(): SelectableElement[] {
        return this._selection.selectedItems;
    }
    set selectedItems(items: SelectableElement[]) {
        this._selection.selectedItems = items;
    }

    @property({ attribute: true, reflect: false })
    get selected(): string {
        return this._selection.selected;
    }
    set selected(value: string) {
        this._selection.selected = value;
    }

    override connectedCallback(): void {
        super.connectedCallback();
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any>): void {
        // Apply the selected attribute after the first render since the items
        // won't be part of the DOM until after the render.
        const selectedAttr = this.getAttribute("selected") ?? "";
        if (selectedAttr) {
            this.selected = selectedAttr;
        }
    }

    override render() {
        return html`<slot></slot>`;
    }
}

export type AnchorLike = {
    href: string | undefined;
    target?: string | undefined;
    disabled?: boolean;
};

export class AnchorProxyController implements ReactiveController {
    private _anchor: HTMLAnchorElement | null = null;

    constructor(private readonly _host: LitElement & AnchorLike) {
        _host.addController(this);
    }

    get anchor() {
        if (!this._host.href) {
            return null;
        }
        if (!this._anchor) {
            this._anchor = document.createElement("a");
        }
        // Always update attributes just in case ours have changed.
        this._anchor.href = this._host.href;
        this._anchor.target = this._host.target ?? "";
        return this._anchor;
    }

    hostConnected(): void {
        this._host.addEventListener("click", this._handleHostClick);
    }

    public get disabled() {
        const host = this._host;
        return host.disabled || host.hasAttribute("disabled") || host.ariaDisabled;
    }

    private _handleHostClick = (e: MouseEvent) => {
        if (this.disabled) {
            e.stopImmediatePropagation();
            e.preventDefault();
        }
        this.anchor?.click();
    };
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

    constructor() {
        super();
        new AnchorProxyController(this);
    }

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

    override connectedCallback(): void {
        super.connectedCallback();
        this.setAttribute("role", "menuitem");
    }

    override render() {
        return html`<slot></slot>`;
    }
}
