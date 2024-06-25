/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GlButton } from "./button";

/**
 * Like the standard `click` event, but directly captures the source <gl-button> element to make it easier when using
 * event delegation. It always bubbles and is composed.
 */
export class ButtonClickEvent extends Event {
    constructor(public readonly source: GlButton) {
        super("--button-click", { bubbles: true, composed: true });
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--button-click": ButtonClickEvent;
    }
}
