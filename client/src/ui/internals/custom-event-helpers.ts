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

export type GlOtherEvent = CustomEvent<{ value: string }>;
export type GlChangeEvent = CustomEvent<Record<PropertyKey, never>>;
export type GlNoneEvent = CustomEvent<void>;

declare global {
    interface GlEventMap {}
}

type EventWithDetail = CustomEvent<Record<PropertyKey, unknown>>;
type EventWithEmptyDetail = CustomEvent<Record<PropertyKey, never>>;
type EventDetailType<T extends keyof GlEventMap> = GlEventMap[T]["detail"];
type HasOptionalProperties<T> = Partial<T> extends T ? never : T;
type HasNonOptionalDetail<T extends keyof GlEventMap> =
    HasOptionalProperties<EventDetailType<T>> extends never ? never : T;
// Checks event types that require non-empty details
type HasRequiredDetail<T extends keyof GlEventMap> =
    // All events that have details
    GlEventMap[T] extends EventWithDetail
        ? // That are not empty
          GlEventMap[T] extends EventWithEmptyDetail
            ? never
            : // And have one required property
              HasNonOptionalDetail<T>
        : never;

// All registered events with detail
export type GlEventsWithDetail = {
    [EventType in keyof GlEventMap as HasRequiredDetail<EventType>]: true;
};
// All registered events without detail
export type GlEventsWithoutDetail = Omit<GlEventMap, keyof GlEventsWithDetail>;
// All registered events
export type GlValidEvents = GlEventsWithDetail | GlEventsWithoutDetail;

export type GlEventInit<T extends keyof GlEventMap> = CustomEventInit<
    EventDetailType<T>
>;

/** Emits a glimmer custom event with convenient defaults and strong typing. */
export function emitGlEvent<T extends keyof GlEventsWithoutDetail>(
    target: EventTarget,
    name: T,
    options?: GlEventInit<T> | undefined,
): GlEventMap[T];
export function emitGlEvent<T extends keyof GlEventsWithDetail>(
    target: EventTarget,
    name: T,
    options: GlEventInit<T>,
): GlEventMap[T];
export function emitGlEvent<T extends keyof GlValidEvents>(
    target: EventTarget,
    name: T,
    options?: GlEventInit<T> | undefined,
): GlEventMap[T] {
    const event = new CustomEvent(name, {
        bubbles: true,
        cancelable: false,
        composed: true,
        detail: {},
        ...options,
    });

    target.dispatchEvent(event);

    return event as GlEventMap[T];
}
