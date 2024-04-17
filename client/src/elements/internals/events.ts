/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Custom events emitted by Glimmer elements
 */

type EmptyDetail = Record<PropertyKey, never>;

export type GlChangeEvent = CustomEvent<EmptyDetail>;
export type GlAxisHomeEvent = CustomEvent<{ name: string }>;

declare global {
    interface GlEventMap {
        "gl-change": GlChangeEvent;
        "gl-axis-home": GlAxisHomeEvent;
    }
}
