/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { DeferredPromise } from "@glimmer/common/async";
import type { EditorState } from "./editor";

export class EditorCloseEvent extends Event {
    constructor(public readonly force: boolean = false) {
        super("--workbench-editor-close", { bubbles: true, composed: true });
    }
}

export class EditorChangeEvent<T extends object> extends Event {
    constructor(public readonly editor: EditorState<T>) {
        super("--workbench-editor-change", { bubbles: true, composed: true });
    }
}

export class EditorSubmitEvent<T extends object> extends Event {
    constructor(
        public readonly editor: EditorState<T>,
        public readonly promise: DeferredPromise<boolean>,
    ) {
        super("--workbench-editor-submit", { bubbles: true, composed: true });
    }
}

export class EditorSavedEvent<T extends object> extends Event {
    constructor(public readonly editor: EditorState<T>) {
        super("--workbench-editor-saved", { bubbles: true, composed: true });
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

declare global {
    interface GlobalEventHandlersEventMap {
        "--workbench-editor-close": EditorCloseEvent;
        "--workbench-editor-change": EditorChangeEvent<object>;
        "--workbench-editor-submit": EditorSubmitEvent<object>;
        "--workbench-editor-saved": EditorSavedEvent<object>;
        "--workbench-item-action": ItemActionEvent<object>;
    }
}
