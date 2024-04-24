/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "./string";
import { ValueNotifier } from "./value-notifier";

/**
 * A property decorator that transparently wraps the property with ValueNotifier
 * and adds an `on${name}Change` event.
 *
 * Note, due to the fact that decorators can't change the type of the decorated
 * property's enclosing class, you must still provide a definition for the event
 * property.
 *
 * Example:
 * ```ts
 * class Example {
 *   @observable()
 *   exampleValue: string = "";
 *   onExampleValueChange!: Event<string>;
 * }
 * ```
 */
export function observable<ValueType>() {
    return (proto: object, name: string) => {
        const oldDescriptor = Object.getOwnPropertyDescriptor(proto, name);
        const { propertyDescriptor, eventDescriptor } = makeDescriptors<ValueType>();

        if (oldDescriptor) {
            throw Error("can not use @observable on a property with an accessor");
        } else {
            Object.defineProperty(proto, name, propertyDescriptor);
        }

        const eventName = `on${uppercaseFirstLetter(name)}Change`;
        Object.defineProperty(proto, eventName, eventDescriptor);
    };
}

function makeDescriptors<ValueType>() {
    /* Note: the descriptor is added to the *prototype*, so writing this as
    a normal instance getter/setter would work as if it were a static property.
    A WeakMap is used to map an instance to a value. */
    const valueMap = new WeakMap<any, ValueNotifier<ValueType>>();

    const getNotifier = (instance: any) => {
        let notifier = valueMap.get(instance);
        if (!notifier) {
            notifier = new ValueNotifier<ValueType>();
            valueMap.set(instance, notifier);
        }
        return notifier;
    };

    const propertyDescriptor = {
        get: function (this) {
            return getNotifier(this).get();
        },
        set: function (this, value: ValueType) {
            getNotifier(this).set(value);
        },
        configurable: true,
        enumerable: true,
    };

    const eventDescriptor = {
        get: function (this) {
            return getNotifier(this).onChange;
        },
    };

    return { propertyDescriptor, eventDescriptor };
}
