/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { IDisposable } from "@glimmer/common/disposable";
import { listen } from "@glimmer/common/dom/events";
import { isFunction, isString } from "@glimmer/common/types";
import { DisposableController, LitElement } from "@glimmer/lit";
import styles from "./glimmer-element.styles";

/**
 * Base element for all Glimmer UI elements.
 */
export class GlimmerElement extends LitElement {
    static override styles = [styles];

    public disposables = new DisposableController(this);

    protected listen<K extends keyof GlobalEventHandlersEventMap>(
        type: K,
        handler: (event: GlobalEventHandlersEventMap[K]) => void,
        options?: boolean | AddEventListenerOptions,
    ): IDisposable;
    protected listen<K extends keyof GlobalEventHandlersEventMap>(
        target: EventTarget,
        type: K,
        handler: (event: GlobalEventHandlersEventMap[K]) => void,
        options?: boolean | AddEventListenerOptions,
    ): IDisposable;
    protected listen(
        target: EventTarget,
        type: string,
        handler: EventListenerOrEventListenerObject,
        options?: boolean | AddEventListenerOptions,
    ): IDisposable;
    protected listen(
        type: string,
        handler: EventListenerOrEventListenerObject,
        options?: boolean | AddEventListenerOptions,
    ): IDisposable;
    /**
     * Adds an event listener and keeps track of it in `this.disposables`, ensuring that it is automatically cleaned
     * up when this element is disconnected.
     *
     * There's two variants of this, one which takes a target as the first parameter and another which assumes this
     * as the target.
     *
     * @example
     * ```ts
     * this.listen("click", this.handleClick);
     * this.listen(window, "click", this.handleClick);
     * ```
     *
     * @param type
     * @param handler
     * @param options
     */
    protected listen(
        targetOrType: EventTarget | string,
        typeOrHandler: string | EventListenerOrEventListenerObject,
        handlerOrOptions?: EventListenerOrEventListenerObject | boolean | AddEventListenerOptions,
        optionsOrUndef?: boolean | AddEventListenerOptions,
    ): IDisposable {
        let target: EventTarget;
        let type: string;
        let handler: EventListenerOrEventListenerObject;
        let options: boolean | AddEventListenerOptions;

        if (isString(targetOrType)) {
            // eslint-disable-next-line @typescript-eslint/no-this-alias
            target = this;
            type = targetOrType;
            handler = typeOrHandler as EventListenerOrEventListenerObject;
            options = handlerOrOptions as boolean | AddEventListenerOptions;
        } else {
            target = targetOrType;
            type = typeOrHandler as string;
            handler = handlerOrOptions as EventListenerOrEventListenerObject;
            options = optionsOrUndef as boolean | AddEventListenerOptions;
        }

        if (isFunction(handler)) {
            handler = handler.bind(this);
        }

        return this.disposables.add(listen(target, type, handler, options))[0];
    }
}
