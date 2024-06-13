/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { dasherize } from "@glimmer/common/string";
import type { Constructor } from "@glimmer/common/types";
import {
    LitElement,
    customElement,
    property as litProperty,
    type PropertyDeclaration,
    type StateDeclaration,
} from "./aliases";

/**
 * Register a class as a custom element
 *
 * Like Lit's `@customElement` decorator, but automatically dasherizes the
 * class name to determine the element tag name.
 */
export function element(target: Constructor<LitElement>) {
    const name = dasherize(target.name);
    return customElement(name)(target);
}

/**
 * Alias for Lit's `@property` decorator that automatically dasherizes the
 * property name, so for example `xyJogStep` becomes `xy-jog-step`. Attributes
 * are also reflected by default.
 */
export function attribute(options?: PropertyDeclaration): PropertyDecorator {
    // eslint-disable-next-line @typescript-eslint/ban-types
    return (proto: Object, name: string | symbol): any => {
        options = { attribute: dasherize(name), reflect: true, ...options };
        return litProperty(options)(proto, name);
    };
}

/** Like `@attribute` but specifies Boolean as the type. */
export function booleanAttribute(options?: PropertyDeclaration): PropertyDecorator {
    return attribute({ type: Boolean, ...options });
}

/** Like `@attribute` but specifies Number as the type. */
export function numberAttribute(options?: PropertyDeclaration): PropertyDecorator {
    return attribute({ type: Number, ...options });
}

/**
 * Alias for Lit's `@property` decorator that sets `{attribute: false}`, marking
 * a reactive property that should only be set from scripts and not via HTML
 * attributes, hence the name "dotProperty" since they would be set in Lit
 * templates using `<element .property=${value}>`. Basically, `@state` but
 * intended to be used by other classes. This is useful for passing objects from
 * parent to child elements, similar to React/Vue "props".
 *
 * The name is **not** dasherized.
 */
export function dotProperty(options?: StateDeclaration) {
    // eslint-disable-next-line @typescript-eslint/ban-types
    return (proto: Object, name: string | symbol): any => {
        const fullOptions: PropertyDeclaration = { attribute: false, reflect: true, ...options };
        return litProperty(fullOptions)(proto, name);
    };
}
