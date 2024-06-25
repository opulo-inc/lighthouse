/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export class EditorCloseEvent extends Event {
    constructor() {
        super("--workbench-editor-close", { bubbles: true, composed: true });
    }
}

export class EditorChangeEvent extends Event {
    constructor() {
        super("--workbench-editor-change", { bubbles: true, composed: true });
    }
}

export class EditorSubmitEvent extends Event {
    constructor() {
        super("--workbench-editor-submit", { bubbles: true, composed: true });
    }
}

export class ItemActionEvent<T extends object> extends Event {
    constructor(
        public readonly item: T,
        public readonly action: string,
    ) {
        super("--workbench-item-action", {
            bubbles: true,
            composed: true,
        });
    }
}
