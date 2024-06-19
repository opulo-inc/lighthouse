/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GlDynamicTab } from "./dynamic-tab";

export class TabCloseEvent extends Event {
    constructor(
        public readonly tab: GlDynamicTab,
        public readonly next: GlDynamicTab | null,
    ) {
        super("--tab-close", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

export class TabChangeEvent extends Event {
    constructor(public readonly tab: GlDynamicTab | null) {
        super("--tab-change", {
            bubbles: true,
            composed: true,
            cancelable: true,
        });
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--tab-close": TabCloseEvent;
        "--tab-change": TabChangeEvent;
    }
}
