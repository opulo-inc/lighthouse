/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export class PopoverOpenEvent extends Event {
    constructor() {
        super("--popover-open", { bubbles: true, composed: true });
    }
}

export class PopoverCloseEvent extends Event {
    constructor() {
        super("--popover-close", { bubbles: true, composed: true });
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--popover-open": PopoverOpenEvent;
        "--popover-close": PopoverCloseEvent;
    }
}
