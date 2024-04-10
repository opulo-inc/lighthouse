/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IDisposable } from "../disposable";

/**
 * Helpers for DOM-based EventTargets, like Elements.
 */

/**
 * A helper that adds an event listener to an existing EventTarget and wraps
 * it as a Disposable. When disposed, the event listener is removed from the
 * target. This brings the functionality of Events.on() to generic EventTargets,
 * like DOM elements.
 */
export function listen<K extends keyof GlobalEventHandlersEventMap>(
    target: EventTarget,
    type: K,
    handler: (event: GlobalEventHandlersEventMap[K]) => void,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable;
export function listen(
    target: EventTarget,
    type: string,
    handler: EventListenerOrEventListenerObject | null,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable;
export function listen(
    target: EventTarget,
    type: string,
    handler: EventListenerOrEventListenerObject | null,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable {
    target.addEventListener(type, handler, use_capture_or_options);
    return {
        dispose: () => {
            target.removeEventListener(type, handler, use_capture_or_options);
        },
    };
}

/**
 * Adds a delegated DOM event listener, which listens for events on `parent`
 * that occur from or within children matching `match`.
 */
export function delegate<K extends keyof GlobalEventHandlersEventMap>(
    target: EventTarget,
    match: string,
    type: K,
    handler: (
        event: GlobalEventHandlersEventMap[K],
        source: HTMLElement,
    ) => void,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable;
export function delegate(
    parent: EventTarget,
    match: string,
    type: string,
    handler: (evt: Event, source: HTMLElement) => void,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable;
export function delegate(
    parent: EventTarget,
    match: string,
    type: string,
    handler: (evt: Event, source: HTMLElement) => void,
    use_capture_or_options?: boolean | AddEventListenerOptions,
): IDisposable {
    return listen(
        parent,
        type,
        (e) => {
            const el = (e.target as HTMLElement).closest(match);
            if (!el) {
                return;
            }
            handler(e, el as HTMLElement);
        },
        use_capture_or_options,
    );
}
