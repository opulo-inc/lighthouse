/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { type IDisposable } from "./disposable";
import { isString } from "./types";

/*
Event helpers. Most of this is based on:
- https://github.com/microsoft/vscode/blob/main/src/vs/base/common/event.ts
- https://github.com/sindresorhus/emittery
- https://github.com/theacodes/kicanvas/blob/main/src/base/events.ts

If more advanced event stuff is needed, it may make sense to switch to Emittery
or adopt VSCode's event system.
*/

export interface GenericEventMap {
    [key: string]: Event;
}

export interface GenericCustomEventMap {
    [key: string]: CustomEvent;
}

/**
 * Specialized EventTarget that makes it easier to remove and manage listeners,
 * as well as other niceties like on(), off(), and once().
 */
export class Events<EventMap = GenericEventMap> extends EventTarget {
    /**
     * Override of EventTarget.addEventListener that returns an IDiposable that
     * can be used to remove the event listener.
     * [MDN Reference](https://developer.mozilla.org/docs/Web/API/EventTarget/addEventListener)
     */
    override addEventListener(
        type: string,
        callback: EventListenerOrEventListenerObject,
        options?: AddEventListenerOptions | boolean,
    ): IDisposable {
        super.addEventListener(type, callback, options);

        return {
            dispose: () => {
                this.removeEventListener(type, callback, options);
            },
        };
    }

    /** Alias for addEventListener(), but with typing. */
    public on<EventName extends keyof EventMap>(
        type: EventName,
        callback: (event: EventMap[EventName]) => any,
        options?: AddEventListenerOptions | boolean,
    ): IDisposable {
        return this.addEventListener(
            type as string,
            callback as EventListener,
            options,
        );
    }

    /** Listens for an event just once. Returns a Promise that is resolved
     * when the event fires.
     */
    public once<EventName extends keyof EventMap>(
        type: EventName,
        callback?: (event: EventMap[EventName]) => any,
        options?: AddEventListenerOptions,
    ): Promise<EventMap[EventName]> {
        if (options === undefined) {
            options = {};
        }

        options.once = true;

        return new Promise((resolve, _) => {
            // Skip creating the disposable, it's not needed in this case.
            super.addEventListener(
                type as string,
                (event: Event) => {
                    resolve(event as EventMap[EventName]);
                    if (callback) {
                        callback(event as EventMap[EventName]);
                    }
                },
                options,
            );
        });
    }

    /** Alias for removeEventListener(), though you should probably call
     * dispose() on the value returned from on()/addEventListener()
     */
    public off(
        type: string,
        callback: EventListenerOrEventListenerObject | null,
        options?: AddEventListenerOptions | boolean,
    ) {
        return this.removeEventListener(type, callback, options);
    }

    /** Alias for dispatchEvent() as well as shortcut for dispatching a
     * generic CustomEvent.
     */
    public emit(event: Event): boolean;
    public emit<T = any>(type: string, options?: CustomEventInit<T>): boolean;
    public emit<T = any>(
        event_or_type: Event | string,
        options?: CustomEventInit<T>,
    ): boolean {
        let event = event_or_type;
        if (isString(event)) {
            event = new CustomEvent(event, options);
        }
        return super.dispatchEvent(event);
    }
}
