/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { ReactiveController, ReactiveControllerHost } from "./aliases";

export const defaultSlot = Symbol("[default]");

type SlotName = string | typeof defaultSlot;

/**
 * A reactive controller that provides straightforward ways of checking
 * whether a slot has assigned elements.
 *
 * This is based on Shoelace's HasSlotController.
 *
 * See:
 * - https://github.com/shoelace-style/shoelace/blob/9767e84d2632cbf3ccf059a2946669f857bf4e1a/src/internal/slot.ts
 */
export class SlotPresenceController implements ReactiveController {
    host: ReactiveControllerHost & Element;
    observedSlots: Set<SlotName>;

    constructor(host: ReactiveControllerHost & Element, ...observedSlots: SlotName[]) {
        (this.host = host).addController(this);
        this.observedSlots = new Set(observedSlots);
    }

    has(slotName?: string) {
        return slotName ? this._hasNamedSlot(slotName) : this._hasDefaultSlot();
    }

    private _hasDefaultSlot() {
        for (const node of this.host.childNodes) {
            if (node.nodeType == node.TEXT_NODE && node.textContent?.trim() !== "") {
                return true;
            }

            if (node.nodeType == node.ELEMENT_NODE) {
                const el = node as HTMLElement;
                if (!el.hasAttribute("slot")) {
                    return true;
                }
            }
        }
        return false;
    }

    private _hasNamedSlot(name: string) {
        return this.host.querySelector(`:scope > [slot="${name}"]`) !== null;
    }

    hostConnected() {
        this.host.shadowRoot?.addEventListener("slotchange", this._handleSlotChange);
    }

    hostDisconnected() {
        this.host.shadowRoot?.removeEventListener("slotchange", this._handleSlotChange);
    }

    private _handleSlotChange = (event: Event) => {
        const slot = event.target as HTMLSlotElement;
        const slotName = slot.name || defaultSlot;

        if (this.observedSlots.has(slotName)) {
            this.host.requestUpdate();
        }
    };
}
