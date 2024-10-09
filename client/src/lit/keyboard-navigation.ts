/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { LitElement, ReactiveController, ReactiveControllerHost } from "./aliases";

/**
 * Provides keyboard (arrow-key) navigation for a subtree of "virtually" focusable elements,
 * such as a dropdown menu or combobox.
 *
 * Refs:
 * - https://developer.mozilla.org/en-US/docs/Web/Accessibility/Keyboard-navigable_JavaScript_widgets
 * - https://developer.mozilla.org/en-US/docs/Web/Accessibility/An_overview_of_accessible_web_applications_and_widgets
 * - https://open-ui.org/components/focusgroup.explainer/
 * - https://opensource.adobe.com/spectrum-web-components/tools/roving-tab-index/
 */

export interface IKeyboardFocusable {
    kbdFocus: boolean;
}

export type IKeyboardFocusableElement = IKeyboardFocusable & HTMLElement;

export class KeyboardFocusEvent extends Event {
    constructor(type: "--keyboardfocusin" | "--keyboardfocusout") {
        super(type, {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}
export class KeyboardNavigationEvent extends Event {
    constructor(type: "--keyboardnavigationenabled" | "--keyboardnavigationdisabled") {
        super(type, {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

export type KeyboardNavigationControllerOptions = {
    elements: () => IKeyboardFocusableElement[];

    direction?: "vertical" | "horizontal";

    /** Called when the user uses the keyboard to select and item. By default, calles .click() */
    activate?: (el: IKeyboardFocusableElement) => void;

    /** Manual activation requires enter or space to select an item, whereas automatic activation calls activate() when an item is focused. */
    activation?: "manual" | "automatic";

    /**
     * Remembers the last keyboard-focused item when navigating away and then
     * back to the focusable parent. Defaults to true.
     */
    memory?: boolean;
};

export class KeyboardNavigationController implements ReactiveController {
    private _options: Required<KeyboardNavigationControllerOptions>;
    private _current: IKeyboardFocusableElement | null = null;
    private _enabled = false;

    constructor(
        private readonly _host: ReactiveControllerHost & LitElement,
        options: KeyboardNavigationControllerOptions,
    ) {
        this._options = {
            memory: false,
            direction: "vertical",
            activate(el) {
                el.click();
            },
            activation: "manual",
            ...options,
        };
        _host.addController(this);
    }

    hostConnected(): void {
        this._host.addEventListener("keydown", this._handleKeyDown);
        this._host.addEventListener("focusin", this._handleFocusIn);
        this._host.addEventListener("focusout", this._handleFocusOut);
    }

    hostDisconnected(): void {
        this._host.removeEventListener("keydown", this._handleKeyDown);
    }

    hostUpdated() {
        this.clearCachedElements();
    }

    /** Enables keyboard-based navigation and shows the keyboard focus ring */
    enable() {
        this._enabled = true;
        this.applyFocus("nearest");
        this._host.dispatchEvent(new KeyboardNavigationEvent("--keyboardnavigationenabled"));
    }

    private _maybeEnable() {
        if (!this.enabled) {
            this.enable();
        }
    }

    /** Disables keyboard-based navigation and hides the keyboard focus ring */
    disable() {
        this._enabled = false;
        this.clearFocus();
        this._host.dispatchEvent(new KeyboardNavigationEvent("--keyboardnavigationdisabled"));
    }

    get enabled(): boolean {
        return this._enabled;
    }

    /** The current keyboard-focused element */
    get current(): IKeyboardFocusableElement | null {
        return this._current;
    }

    set current(value: IKeyboardFocusableElement | null) {
        this._current = value;
        this.applyFocus("nearest");
    }

    private _cachedElements: IKeyboardFocusableElement[] | null = null;

    /** All possible keyboard-focusable elements */
    get elements() {
        if (!this._cachedElements) {
            this._cachedElements = this._options.elements();
        }
        return this._cachedElements;
    }

    /** The subset of elements() that aren't hidden */
    get focusableElements() {
        return this.elements.filter((el) => !el.hidden && !el.ariaHidden);
    }

    clearCachedElements() {
        this._cachedElements = null;
    }

    /** Show the keyboard focus ring on the current element */
    applyFocus(scrollTo: "start" | "end" | "nearest" = "nearest") {
        if (!this._enabled) {
            return;
        }
        for (const el of this.elements) {
            const isCurrent = el === this._current;

            // Don't fire the focus event again.
            if (el.kbdFocus && isCurrent) {
                continue;
            }

            // Fire the focusout event if the selection has changed.
            if (el.kbdFocus && !isCurrent) {
                el.kbdFocus = false;
                el.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusout"));
                continue;
            }

            if (!isCurrent) {
                continue;
            }

            el.kbdFocus = true;
            el.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusin"));
            el.scrollIntoView({ behavior: "auto", block: scrollTo, inline: scrollTo });
            if (this._options.activation == "automatic") {
                this.activateCurrent();
            }
        }
    }

    /** Hide the keyboard focus ring */
    clearFocus() {
        for (const el of this.elements) {
            if (el.kbdFocus) {
                el.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusout"));
            }
            el.kbdFocus = false;
        }
    }

    /** Move keyboard focus to the previous non-hidden element */
    focusPrevious() {
        const currentIndex = !this._current ? -1 : this.focusableElements.indexOf(this._current);
        const prevIndex = Math.max(0, currentIndex - 1);
        this._current?.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusout"));
        this._current = this.focusableElements[prevIndex] ?? null;
        this.applyFocus("nearest");
    }

    /** Move keyboard focus to the next non-hidden element */
    focusNext() {
        const currentIndex = !this._current ? -1 : this.focusableElements.indexOf(this._current);
        const nextIndex = Math.min(this.focusableElements.length - 1, currentIndex + 1);
        this._current?.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusout"));
        this._current = this.focusableElements[nextIndex] ?? null;
        this.applyFocus("nearest");
    }

    /** Activate (click) the currently focused element */
    activateCurrent() {
        if (this._current && this.focusableElements.includes(this._current)) {
            this._options.activate(this._current);
        }
    }

    private _handleFocusIn = (e: FocusEvent) => {
        if (!this._options.memory) {
            this.current = this.focusableElements[0] ?? null;
            this._current?.dispatchEvent(new KeyboardFocusEvent("--keyboardfocusin"));
        }
    };

    private _handleFocusOut = (e: FocusEvent) => {
        this.disable();
    };

    private _handleKeyDown = (e: KeyboardEvent) => {
        const nextKey = this._options.direction == "horizontal" ? "ArrowRight" : "ArrowDown";
        const prevKey = this._options.direction == "horizontal" ? "ArrowLeft" : "ArrowUp";

        if (e.code == prevKey) {
            e.preventDefault();
            this._maybeEnable();
            this.focusPrevious();
        }
        if (e.code == nextKey) {
            e.preventDefault();
            this._maybeEnable();
            this.focusNext();
        }
        if ((e.code == "Enter" || e.code == "Space") && this.enabled) {
            e.preventDefault();
            this._maybeEnable();
            this.activateCurrent();
        }
    };
}
