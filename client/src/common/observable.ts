/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Event } from "./events";
import { uppercaseFirstLetter } from "./string";
import { RecordNotifier, ValueNotifier } from "./value-notifier";
export { type RecordChangeEvent, type RecordChangeEventData } from "./value-notifier";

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
    const descriptors = makeDescriptors<ValueType, ValueNotifier<ValueType>>(() => {
        return new ValueNotifier();
    });

    return makeDecorator("observable", descriptors);
}

/**
 * Like `@observable`, but designed for Records, uses `RecordNotifier` under the covers.
 */
export function observableRecord<ValueType extends Record<string, unknown>>() {
    const descriptors = makeDescriptors<ValueType, RecordNotifier<ValueType>>(() => {
        return new RecordNotifier();
    });
    return makeDecorator("observableRecord", descriptors);
}

interface Notifier<T> {
    get(): T;
    set(value: T): void;
    onChange: Event<unknown>;
    notify(): void;
}

function makeDecorator(
    decoratorName: string,
    descriptors: {
        propertyDescriptor: PropertyDescriptor;
        eventDescriptor: PropertyDescriptor;
        notifyDescriptor: PropertyDescriptor;
    },
) {
    return (proto: object, name: string) => {
        const oldDescriptor = Object.getOwnPropertyDescriptor(proto, name);
        const { propertyDescriptor, eventDescriptor, notifyDescriptor } = descriptors;

        if (oldDescriptor) {
            throw Error(`can not use @${decoratorName} on a property with an accessor`);
        } else {
            Object.defineProperty(proto, name, propertyDescriptor);
        }

        const eventName = `on${uppercaseFirstLetter(name)}Change`;
        Object.defineProperty(proto, eventName, eventDescriptor);

        const notifyName = `notify${uppercaseFirstLetter(name)}Change`;
        Object.defineProperty(proto, notifyName, notifyDescriptor);
    };
}

function makeDescriptors<ValueType, NotifierType extends Notifier<ValueType>>(makeNotifier: () => NotifierType) {
    /* Note: the descriptor is added to the *prototype*, so writing this as
    a normal instance getter/setter would work as if it were a static property.
    A WeakMap is used to map an instance to a value. */
    const valueMap = new WeakMap<any, NotifierType>();

    const getNotifier = (instance: any): NotifierType => {
        let notifier = valueMap.get(instance);
        if (!notifier) {
            notifier = makeNotifier();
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

    const notifyDescriptor = {
        get: function (this) {
            return getNotifier(this).notify;
        },
    };

    return { propertyDescriptor, eventDescriptor, notifyDescriptor };
}
