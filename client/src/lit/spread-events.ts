/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isFunction } from "@glimmer/common/types";
import { AsyncDirective, directive, noChange, type ElementPart } from "./aliases";

type UntypedEventListenerMap = Record<string, EventListenerOrEventListenerObject>;
type TypedEventListenerMap = {
    [K in keyof GlobalEventHandlersEventMap]?: (event: GlobalEventHandlersEventMap[K]) => any;
};

/**
 * Similar to spreadProps, styleMap, classMap, this applies a map of event handlers to
 * the element.
 *
 * This is loosely based on Spectrum's `SpreadDirective` and OpenWC's `spreadEvents`. Unlike those, it does not
 * presently support passing options for addEventListener.
 *
 * @example
 * ```ts
 * return html`<button ${spreadEvents({"change", this._handleChange})}>`;
 * ```
 *
 * Refs:
 * - https://github.com/adobe/spectrum-web-components/blob/main/test/lit-helpers.ts
 * - https://github.com/open-wc/open-wc/blob/master/packages/lit-helpers/src/spread.ts
 */
class SpreadEventsDirective extends AsyncDirective implements EventListenerObject {
    host!: object;
    element!: Element;
    private _eventHandlers: UntypedEventListenerMap = {};

    render(_eventMap: TypedEventListenerMap | UntypedEventListenerMap): symbol {
        return noChange;
    }

    override update(part: ElementPart, [eventMap]: Parameters<this["render"]>) {
        if (this.element !== part.element) {
            this.element = part.element;
        }
        this.host = part.options?.host || this.element;
        this._apply(eventMap as UntypedEventListenerMap);
        this._groom(eventMap as UntypedEventListenerMap);
        this._eventHandlers = eventMap as UntypedEventListenerMap;
    }

    private _apply(eventMap: UntypedEventListenerMap): void {
        if (!eventMap) return;
        const { _eventHandlers: prevHandlers, element } = this;
        for (const [key, val] of Object.entries(eventMap)) {
            if (val === prevHandlers[key]) {
                continue;
            }
            const prevHandler = prevHandlers[key];
            if (prevHandler) {
                element.removeEventListener(key, this);
            }
            element.addEventListener(key, this);
        }
    }

    private _groom(data: UntypedEventListenerMap) {
        const { _eventHandlers: prevHandlers, element } = this;
        if (!prevHandlers) return;
        for (const [key, _] of Object.entries(prevHandlers)) {
            if (!data || !(key in data)) {
                element.removeEventListener(key, this);
            }
        }
    }

    handleEvent(event: Event): void {
        const handler = this._eventHandlers[event.type];
        if (isFunction(handler)) {
            handler.call(this.host, event);
        } else if (handler) {
            handler.handleEvent(event);
        }
    }

    override disconnected() {
        const { _eventHandlers: _prevMap, element } = this;
        for (const [key, _] of Object.entries(_prevMap)) {
            element.removeEventListener(key, this);
        }
    }

    override reconnected() {
        const { _eventHandlers: prevData, element } = this;
        for (const [key, _] of Object.entries(prevData)) {
            element.addEventListener(key, this);
        }
    }
}

export const spreadEvents = directive(SpreadEventsDirective);
