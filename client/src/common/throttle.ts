/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Throttle and debounce utilities.
 *
 * Re-worked from:
 * - https://github.com/github/mini-throttle
 */

interface Throttled<ArgsT extends unknown[]> {
    (...args: ArgsT): void;
    cancel(): void;
}

export function throttle<ArgsT extends unknown[]>(
    target: (...args: ArgsT) => unknown,
    interval: number = 0,
): Throttled<ArgsT> {
    let last = 0;
    let timer: ReturnType<typeof setTimeout>;

    function wrapped(this: unknown, ...args: ArgsT): undefined {
        const delta = Date.now() - last;

        if (delta > interval) {
            last = Date.now();
            target.apply(this, args);
        } else {
            clearTimeout(timer);
            timer = setTimeout(() => {
                last = Date.now();
                target.apply(this, args);
            }, interval - delta);
        }
    }

    wrapped.cancel = () => {
        clearTimeout(timer);
    };

    return wrapped;
}
