/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement } from "lit";
import type { Glimmer } from "../../core/glimmer";
import { getGlimmer } from "../../core/globals";
import {
    emitGlEvent,
    type GlEventInit,
    type GlEvents,
    type GlEventsWithDetail,
    type GlEventsWithoutDetail,
} from "./event-typing";
import styles from "./glimmer-element.styles";

/** Unique symbols for the unctions on GlimmerElements, to avoid namespace issues. */
export const emit = Symbol("emit");
export const glimmer = Symbol("glimmer");

/**
 * Base element for all Glimmer UI elements.
 */
export class GlimmerElement extends LitElement {
    static override styles = [styles];

    /**
     * Emits a custom event with convenient defaults as well as strong type checking.
     *
     * The event name/type must be defined in GlEventMap.
     */
    protected [emit]<T extends keyof GlEventsWithoutDetail>(
        name: T,
        options?: GlEventInit<T> | undefined,
    ): GlobalGlEventMap[T];
    protected [emit]<T extends keyof GlEventsWithDetail>(name: T, options: GlEventInit<T>): GlobalGlEventMap[T];
    protected [emit]<T extends keyof GlEvents>(name: T, options?: GlEventInit<T> | undefined): GlobalGlEventMap[T] {
        return emitGlEvent(this, name, options);
    }

    protected get [glimmer](): Glimmer {
        return getGlimmer();
    }
}
