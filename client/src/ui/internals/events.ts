/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Custom events emitted by Glimmer elements
 */

export type GlEvent<T> = CustomEvent<T>;

declare global {
    interface GlobalGlEventMap {}
}
