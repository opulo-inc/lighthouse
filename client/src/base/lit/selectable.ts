/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import {
    LitElement,
    LitElementQuery,
    property,
    type MixinBase,
    type MixinReturn,
    type ReactiveController,
    type ReactiveControllerHost,
} from "@glimmer/base/lit";

export type ISelectable = {
    selected: boolean;
    value: string;
} & HTMLElement;

export type IHasSingleSelection = {
    get items(): ISelectable[];
    selected: string;
    selectedItem: ISelectable | null;
};

export type IHasMultiSelection = {
    get items(): ISelectable[];
    selected: string;
    selectedItems: ISelectable[];
};

export type IHasSingleOrMultiSelection = {
    multiple: boolean;
} & IHasSingleSelection &
    IHasMultiSelection;

export type IHasSelection = IHasSingleSelection | IHasMultiSelection | IHasSingleOrMultiSelection;

export class SelectionController implements ReactiveController {
    private _selectionApplied = false;

    constructor(private readonly _host: ReactiveControllerHost & LitElement & IHasSelection) {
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

    get items(): ISelectable[] {
        return LitElementQuery.queryAssignedElements(this._host, { selector: "[role=menuitem]" });
    }

    get selected(): string {
        return this.selectedItem?.value ?? "";
    }
    set selected(value: string) {
        this.selectedItem = this.items.find((e) => e.value == value);
    }
    get selectedItem(): ISelectable | null {
        return (
            this.items.find((e) => {
                return e.selected;
            }) ?? null
        );
    }
    set selectedItem(item: ISelectable | undefined | null) {
        for (const e of this.items) {
            e.selected = e == item;
        }
    }
    get selectedItems(): ISelectable[] {
        return this.items.filter((e) => {
            return e.selected;
        });
    }
    set selectedItems(items: ISelectable[]) {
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

        e.stopPropagation();

        const item = target as ISelectable;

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

export const HasSingleSelection = <T extends MixinBase>(superClass: T) => {
    class HasSingleSelection extends superClass implements IHasSingleSelection {
        private selectionController: SelectionController = new SelectionController(this);

        get items() {
            return this.selectionController.items;
        }

        @property({ attribute: false })
        get selectedItem(): ISelectable | null {
            return this.selectionController.selectedItem;
        }
        set selectedItem(item: ISelectable | undefined | null) {
            this.selectionController.selectedItem = item;
        }

        @property({ attribute: true, reflect: false })
        get selected(): string {
            return this.selectionController.selected;
        }
        set selected(value: string) {
            this.selectionController.selected = value;
        }
    }

    return HasSingleSelection as MixinReturn<T, IHasSingleSelection>;
};

export const HasMultiSelection = <T extends MixinBase>(superClass: T) => {
    class HasMultiSelection extends superClass implements IHasMultiSelection {
        private selectionController: SelectionController = new SelectionController(this);

        get items() {
            return this.selectionController.items;
        }

        @property({ attribute: false })
        get selectedItems(): ISelectable[] {
            return this.selectionController.selectedItems;
        }
        set selectedItems(items: ISelectable[]) {
            this.selectionController.selectedItems = items;
        }

        @property({ attribute: true, reflect: false })
        get selected(): string {
            return this.selectionController.selected;
        }
        set selected(value: string) {
            this.selectionController.selected = value;
        }
    }

    return HasMultiSelection as MixinReturn<T, IHasMultiSelection>;
};

export const HasSingleOrMultiSelection = <T extends MixinBase>(superClass: T) => {
    class HasSingleOrMultiSelection extends superClass implements IHasSingleOrMultiSelection {
        private selectionController: SelectionController = new SelectionController(this);

        get items() {
            return this.selectionController.items;
        }

        @property({ type: Boolean })
        multiple: boolean = false;

        @property({ attribute: false })
        get selectedItem(): ISelectable | null {
            return this.selectionController.selectedItem;
        }
        set selectedItem(item: ISelectable | undefined | null) {
            this.selectionController.selectedItem = item;
        }

        @property({ attribute: false })
        get selectedItems(): ISelectable[] {
            return this.selectionController.selectedItems;
        }
        set selectedItems(items: ISelectable[]) {
            this.selectionController.selectedItems = items;
        }

        @property({ attribute: true, reflect: false })
        get selected(): string {
            return this.selectionController.selected;
        }
        set selected(value: string) {
            this.selectionController.selected = value;
        }
    }

    return HasSingleOrMultiSelection as MixinReturn<T, IHasSingleOrMultiSelection>;
};

export const IsSelectable = <T extends MixinBase>(superClass: T) => {
    class IsSelectable extends superClass implements ISelectable {
        @property({ type: Boolean, reflect: true })
        selected: boolean = false;

        @property({ type: String })
        value: string = "";

        override connectedCallback(): void {
            super.connectedCallback();
            if (!this.hasAttribute("role")) {
                this.setAttribute("role", "menuitem");
            }
        }
    }

    return IsSelectable as MixinReturn<T, ISelectable>;
};
