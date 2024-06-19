/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type DismissReason = "backdrop" | "button" | "escape" | "other";

/**
 * Fired when the user wants to dismiss the dialog.
 *
 * This can be cancelled, which will cause the dialog to remain open.
 */
export class DialogDismissEvent extends Event {
    constructor(public readonly reason: DismissReason) {
        super("--dialog-dismiss", { bubbles: true, cancelable: true, composed: true });
    }
}

/**
 * Fired when the user "submits" a dialog, generally using `<gl-button invoke-action="submit">`.
 *
 * `value` is set to the same property on the button, though it's also accessible via `GlDialog.returnValue`.
 */
export class DialogSubmitEvent extends Event {
    constructor(public readonly value: string) {
        super("--dialog-submit", { bubbles: true, cancelable: true, composed: true });
    }
}

/**
 * Fired after the dialog has closed.
 */
export class DialogCloseEvent extends Event {
    constructor() {
        super("--dialog-close", { bubbles: true, composed: true });
    }
}

declare global {
    interface GlobalEventHandlersEventMap {
        "--dialog-dismiss": DialogDismissEvent;
        "--dialog-submit": DialogSubmitEvent;
        "--dialog-close": DialogCloseEvent;
    }
}
