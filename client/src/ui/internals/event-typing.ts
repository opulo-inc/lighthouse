/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Helpers for typing and emitting custom events.
 *
 * This is largely based on Shoelace's ShoelaceElement code, but tweaked a
 * for our purposes.
 */

declare global {
    interface GlobalGlEventMap {}
}

type CustomEventWithUnknownDetail = CustomEvent<unknown>;
type CustomEventWithWithVoidDetail = CustomEvent<void>;

export type GlEvent<T> = CustomEvent<T>;
type GlEventDetailType<T extends keyof GlobalGlEventMap> = GlobalGlEventMap[T]["detail"];
type GlEventHasDetail<T extends keyof GlobalGlEventMap> =
    // All events that have details
    GlobalGlEventMap[T] extends CustomEventWithUnknownDetail
        ? // That are not empty
          GlobalGlEventMap[T] extends CustomEventWithWithVoidDetail
            ? never
            : T
        : never;

// All registered events with detail
export type GlEventsWithDetail = {
    [EventType in keyof GlobalGlEventMap as GlEventHasDetail<EventType>]: true;
};
// All registered events without detail
export type GlEventsWithoutDetail = Omit<GlobalGlEventMap, keyof GlEventsWithDetail>;
// All registered events
export type GlEvents = GlEventsWithDetail | GlEventsWithoutDetail;
export type GlEventInit<T extends keyof GlobalGlEventMap> = CustomEventInit<GlEventDetailType<T>>;

/** Emits a glimmer custom event with convenient defaults and strong typing. */
export function emitGlEvent<T extends keyof GlEventsWithoutDetail>(
    target: EventTarget,
    name: T,
    options?: GlEventInit<T> | undefined,
): GlobalGlEventMap[T];
export function emitGlEvent<T extends keyof GlEventsWithDetail>(
    target: EventTarget,
    name: T,
    options: GlEventInit<T>,
): GlobalGlEventMap[T];
export function emitGlEvent<T extends keyof GlEvents>(
    target: EventTarget,
    name: T,
    options?: GlEventInit<T> | undefined,
): GlobalGlEventMap[T] {
    const event = new CustomEvent(name, {
        bubbles: true,
        cancelable: false,
        composed: true,
        detail: {},
        ...options,
    });

    target.dispatchEvent(event);

    return event as GlobalGlEventMap[T];
}
