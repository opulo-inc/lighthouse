/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Selectable provides common behaviors for menus, options, and select-like
 * elements.
 */

import { randomID } from "@glimmer/common/string";
import {
    LitElement,
    property,
    type PropertyValueMap,
    type ReactiveController,
    type ReactiveControllerHost,
} from "./aliases";
import {
    KeyboardNavigationController,
    type IKeyboardFocusable,
    type KeyboardNavigationControllerOptions,
} from "./keyboard-navigation";
import { type MixinBase, type MixinReturn } from "./mixin";

export type ISelectable = {
    selected: boolean;
    value: string;
    text: string;
} & IKeyboardFocusable &
    HTMLElement;

export type IHasSingleSelection = {
    selectionController: SelectionController;
    keyboardNavigationController: KeyboardNavigationController;
    get items(): ISelectable[];
    selected: string | null;
    selectedItem: ISelectable | null;
    selectedCallback?(): void;
};

export type IHasMultiSelection = {
    selectionController: SelectionController;
    keyboardNavigationController: KeyboardNavigationController;
    get items(): ISelectable[];
    selected: string | null;
    selectedItems: ISelectable[];
    selectedCallback?(): void;
};

export type IHasSingleOrMultiSelection = {
    multiple: boolean;
} & IHasSingleSelection &
    IHasMultiSelection;

export type IHasSelection = IHasSingleSelection | IHasMultiSelection | IHasSingleOrMultiSelection;

export type SelectionControllerOptions = {
    multiple: boolean;
    role: string;
    itemRole: string;
    noKbd: boolean;
};

/**
 * Reactive controller that provides common functionality used across different
 * types of selection elements.
 */
export class SelectionController implements ReactiveController {
    private _selectionApplied = false;
    private _options: SelectionControllerOptions = {
        multiple: false,
        role: "listbox",
        itemRole: "option",
        noKbd: false,
    };

    constructor(
        private readonly _host: ReactiveControllerHost & LitElement & IHasSelection,
        options?: Partial<SelectionControllerOptions>,
        kbdOptions?: Partial<KeyboardNavigationControllerOptions>,
    ) {
        this._options = { ...this._options, ...options };

        _host.addController(this);

        if (!this._options.noKbd) {
            _host.keyboardNavigationController ??= new KeyboardNavigationController(_host, {
                ...kbdOptions,
                elements: () => [...this.items],
            });
        }
    }

    hostConnected() {
        if (!this._host.hasAttribute("role")) {
            this._host.setAttribute("role", this._options.role);
        }
        this._host.addEventListener("click", this._handleHostClick);
        this._selectionApplied = false;
    }

    hostDisconnected() {
        this._host.removeEventListener("click", this._handleHostClick);
    }

    hostUpdated(): void {
        /* Apply the select attribute if it hasn't already been applied. This
        is required because the child items might not be available during the
        initial hostConnected() call */
        if (!this._selectionApplied) {
            this._selectionApplied = true;
            this.applySelectedAttribute();
        }
    }

    /** Returns true if the host element allows multiple selection */
    get multiple() {
        return this._options.multiple || this._host.hasAttribute("multiple");
    }

    /** Returns an array of all selectable children */
    get items(): ISelectable[] {
        const lightDomItems = this._host.querySelectorAll<ISelectable>(`[role=${this._options.itemRole}]`);
        const shadowDomItems = this._host.renderRoot?.querySelectorAll<ISelectable>(`[role=${this._options.itemRole}]`);
        return [...lightDomItems, ...(shadowDomItems ?? [])];
    }

    /**
     * Returns the value of the currently selected item, or an empty string.
     * If multiple selection is enabled, returns the value of the first selected item.
     */
    get selected(): string {
        return this.selectedItem?.value ?? "";
    }
    /**
     * Sets the currently selected item by value.
     * If multiple selection is enabled, clears the selection and selects the single given item.
     */
    set selected(value: string) {
        this.selectedItem = this.items.find((e) => e.value == value);
    }

    /**
     * Returns the currently selected item or null.
     * If multiple selection is enabled, returns the first selected item.
     * */
    get selectedItem(): ISelectable | null {
        return (
            this.items.find((e) => {
                return e.selected;
            }) ?? null
        );
    }
    /**
     * Sets the currently selected item, or clears the selection if null.
     * If multiple selection is enabled, clears the selection and selects the single given item.
     */
    set selectedItem(item: ISelectable | undefined | null) {
        for (const e of this.items) {
            e.selected = e == item;
        }
    }

    /**
     * Gets a list of currently selected items. If no items are selected, returns an
     * empty list.
     */
    get selectedItems(): ISelectable[] {
        return this.items.filter((e) => {
            return e.selected;
        });
    }
    /**
     * Sets the currently selected items.
     */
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
            return ((e as HTMLElement).getAttribute?.("role") ?? "") === this._options.itemRole;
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

        const kbd = this._host.keyboardNavigationController;
        if (kbd) {
            kbd.current = item;
        }

        this._onChange();
    };

    private _onChange() {
        if (this._host.selectedCallback) {
            this._host.selectedCallback();
        } else {
            this._host.dispatchEvent(
                new Event("change", {
                    cancelable: true,
                    bubbles: true,
                    composed: true,
                }),
            );
        }
    }
}

/**
 * Mixin for an element that supports single selection.
 */
export const HasSingleSelection = <T extends MixinBase>(
    superClass: T,
    options?: Partial<SelectionControllerOptions>,
    kbdOptions?: Partial<KeyboardNavigationControllerOptions>,
) => {
    class HasSingleSelection extends superClass implements IHasSingleSelection {
        selectionController: SelectionController = new SelectionController(this, options, kbdOptions);
        declare keyboardNavigationController: KeyboardNavigationController;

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

/**
 * Mixin for an element that supports multiple selection.
 */
export const HasMultiSelection = <T extends MixinBase>(
    superClass: T,
    options?: Partial<SelectionControllerOptions>,
    kbdOptions?: Partial<KeyboardNavigationControllerOptions>,
) => {
    options = { ...options, multiple: true };

    class HasMultiSelection extends superClass implements IHasMultiSelection {
        selectionController: SelectionController = new SelectionController(this, options, kbdOptions);
        declare keyboardNavigationController: KeyboardNavigationController;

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

/**
 * Mixin for an element that supports both single and multiple selection, depending
 * on the value of the `multiple` attribute.
 */
export const HasSingleOrMultiSelection = <T extends MixinBase>(
    superClass: T,
    options?: Partial<SelectionControllerOptions>,
    kbdOptions?: Partial<KeyboardNavigationControllerOptions>,
) => {
    class HasSingleOrMultiSelection extends superClass implements IHasSingleOrMultiSelection {
        selectionController: SelectionController = new SelectionController(this, options, kbdOptions);
        declare keyboardNavigationController: KeyboardNavigationController;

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

/**
 * Mixin for an element that is selectable within a section element.
 */
export const IsSelectable = <T extends MixinBase>(superClass: T) => {
    class IsSelectable extends superClass implements ISelectable {
        override role: string | null = "option";

        @property({ type: Boolean, reflect: true })
        selected: boolean = false;

        @property({ type: Boolean, reflect: true })
        kbdFocus: boolean = false;

        @property({ type: String })
        value: string = "";

        @property({ type: String })
        get text(): string {
            return this.getAttribute("text") || this.textContent || this.value;
        }
        set text(value: string) {
            this.setAttribute("text", value);
        }

        @property({ type: Boolean, reflect: true })
        disabled: boolean = false;

        override connectedCallback(): void {
            super.connectedCallback();
            this.addEventListener("click", this._selectableHandleClick);
        }

        override disconnectedCallback(): void {
            super.disconnectedCallback();
            this.removeEventListener("click", this._selectableHandleClick);
        }

        protected override updated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
            if (_changedProperties.has("selected")) {
                this.setAttribute("aria-selected", this.selected ? "true" : "false");
            }
        }

        protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
            if (!this.id) {
                this.id = `${this.tagName.toLowerCase()}-${randomID()}`;
            }
        }

        private _selectableHandleClick = (e: MouseEvent) => {
            if (this.disabled || this.inert || this.ariaDisabled === "true") {
                e.preventDefault();
                e.stopPropagation();
            }
        };
    }

    return IsSelectable as MixinReturn<T, ISelectable>;
};
