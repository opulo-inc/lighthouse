/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { EmptyDisposable, type IDisposable } from "./disposable";
import { isSet } from "./types";

/*
Events. Most of this is based on:
- https://github.com/microsoft/vscode/blob/main/src/vs/base/common/event.ts

With some help from:
- https://github.com/sindresorhus/emittery
- https://github.com/theacodes/kicanvas/blob/main/src/base/events.ts

If more advanced event stuff is needed, it may make sense to switch to Emittery
or adopt VSCode's event system.
*/

export type EventCallback<T> = (data: T) => any;

/**
 * A single event, like onChange(), that can be subscribed to by passing it
 * an callback.
 */
export interface Event<T> {
    (listener: EventCallback<T>, thisArg?: any): IDisposable;
}

export interface EmitterOptions {
    /**
     * Optional callback used when a listener throws an error.
     * Defaults to console.error.
     */
    onListenerError?: (e: any) => void;
}

/**
 * Event emitter used to define and fire events.
 *
 * Example:
 *  class Thing {
 *      private readonly _onChange = new Emitter<string>();
 *      public onChange = this._onChange.event;
 *
 *      public update() {
 *          //...
 *          this._onChange.fire(new_value);
 *      }
 *  }
 *
 *  const thing = Thing();
 *  thing.onChange((value) => { console.log(value); });
 *
 */
export class Emitter<T> {
    protected _disposed: boolean = false;
    protected _event?: Event<T>;

    /**
     * A listener or set of listeners.
     * Borrowing from VSCode, since the most common case is a single listener,
     * we optimize to avoid creating a Set unless more than one listener is
     * added. Note that once "upgraded" to a Set, it's never "downgraded" back
     * to a single item.
     */
    protected _listeners: Set<EventCallback<T>> | EventCallback<T> | null =
        null;

    constructor(protected readonly options?: EmitterOptions) {}

    get event(): Event<T> {
        this._event ??= (
            listener: EventCallback<T>,
            thisArg?: any,
        ): IDisposable => {
            if (this._disposed) {
                return EmptyDisposable;
            }

            if (thisArg) {
                listener = listener.bind(thisArg);
            }

            /* Optimization for the common case of a single event listener,
            where we forgo the Set(). */
            if (this._listeners === null) {
                this._listeners = listener;
            } else if (isSet(this._listeners)) {
                this._listeners.add(listener);
            } else {
                // Second listener added, so convert it to a set.
                const first = this._listeners;
                this._listeners = new Set();
                this._listeners.add(first);
                this._listeners.add(listener);
            }

            return {
                dispose: () => {
                    this._removeListener(listener);
                },
            };
        };
        return this._event;
    }

    public fire(data: T) {
        if (!this._listeners) {
            return;
        }

        if (!isSet(this._listeners)) {
            this._deliver(this._listeners, data);
        } else {
            for (const l of this._listeners) {
                this._deliver(l, data);
            }
        }
    }

    public dispose() {
        if (this._disposed) return;
        this._disposed = true;
        this._listeners = null;
    }

    public get hasListeners() {
        if (this._listeners == null) {
            return false;
        }
        if (!isSet(this._listeners)) {
            return true;
        }
        return this._listeners.size > 0;
    }

    private _removeListener(listener: EventCallback<T>) {
        if (this._listeners == undefined) {
            return;
        }
        if (isSet(this._listeners)) {
            this._listeners.delete(listener);
        } else {
            this._listeners = null;
        }
    }

    private _deliver(listener: EventCallback<T>, data: T) {
        try {
            listener(data);
        } catch (err) {
            const handler =
                this.options?.onListenerError ?? _defaultOnListenerError;
            handler(err);
        }
    }
}

/**
 * An Emitter that fires events on the next microtask.
 */
export class DeferredEmitter<T> extends Emitter<T> {
    private _queuedEvents: T[] = [];

    public override fire(data: T) {
        if (!this.hasListeners) {
            return;
        }

        this._queuedEvents.push(data);

        if (this._queuedEvents.length == 1) {
            queueMicrotask(() => {
                for (const d of this._queuedEvents) {
                    super.fire(d);
                }
                this._queuedEvents = [];
            });
        }
    }
}

function _defaultOnListenerError(err: any): void {
    console.error("Unexpected error while invoking event listener", err);
}

/**
 * Event helpers
 */
// eslint-disable-next-line @typescript-eslint/no-namespace
export namespace Event {
    /**
     * Given an event, returns another event which only fires once.
     */
    export function once<T>(event: Event<T>): Event<T> {
        return (listener, thisArg = null) => {
            let result: IDisposable | undefined = undefined;
            let fired = false;

            result = event((e) => {
                if (fired) {
                    return;
                } else if (result) {
                    result.dispose();
                } else {
                    fired = true;
                }

                listener.call(thisArg, e);
            });

            if (fired) {
                result.dispose();
            }

            return result;
        };
    }

    /**
     * Given an event, returns a promise that resolves once the event fires.
     */
    export function promise<T>(event: Event<T>): Promise<T> {
        return new Promise((resolve, _) => {
            once(event)(resolve);
        });
    }
}
