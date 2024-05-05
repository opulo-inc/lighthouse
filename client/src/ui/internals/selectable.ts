/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, LitElementQuery, type ReactiveController, type ReactiveControllerHost } from "@glimmer/base/lit";

export type SelectableElement = {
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
        return LitElementQuery.queryAssignedElements(this._host, { selector: "[role=menuitem]" });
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
