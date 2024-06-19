/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "@glimmer/common/async";
import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, booleanAttribute, element, html, ifDefined, nothing, query, render } from "@glimmer/lit";
import { IsInvokable } from "@glimmer/lit/invokers";
import styles from "./dialog.styles";

type DismissReason = "backdrop" | "button" | "escape" | "other";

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

/**
 *
 * A wrapper over <dialog>, a modal overlay.
 *
 * The major behavioral differences between this and the standard <dialog> element are around how user interaction is
 * handled:
 *
 * - It's always modal, therefore it has no separate `showModal()` method.
 * - It adds the concept of "dismissal", so that the user's intent when closing the dialog can be captured.
 * - By default, it can not be closed by clicking outside of the modal or pressing the escape key. Using
 *   `<gl-dialog dismissable>` allows this.
 * - Dismissable dialogs fire a `--dialog-dismiss` event that can be cancelled to prevent the dialog from closing.
 * - Dialogs can be "submitted" using an invoker like `<gl-button invoke-action="submit">`, which fires a
 *   `--dialog-submit` event and closes the dialog.
 *
 * References:
 * - https://primer.style/components/dialog
 * - https://developer.mozilla.org/en-US/docs/Web/HTML/Element/dialog
 */
@element
export class GlDialog extends IsInvokable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute({ reflect: false })
    override title: string = "";

    @attribute({ reflect: false })
    icon: string | undefined;

    @booleanAttribute()
    dismissable: boolean = false;

    @attribute()
    size: "small" | "medium" | "large" = "medium";

    @attribute()
    placement: "left" | "center" | "right" | undefined;

    public returnValue: string = "";

    public show() {
        this._dialog.showModal();
    }

    public close() {
        this._dialog.close();
        this.dispatchEvent(new DialogCloseEvent());
    }

    public dismiss(reason: DismissReason = "other") {
        if (!this.dismissable) {
            return;
        }

        const shouldClose = this.dispatchEvent(new DialogDismissEvent(reason));

        if (shouldClose) {
            this.close();
        }
    }

    public submit(returnValue?: string) {
        this.returnValue = returnValue ?? this.returnValue;

        const shouldClose = this.dispatchEvent(new DialogSubmitEvent(this.returnValue));

        if (shouldClose) {
            this.close();
        }
    }

    /* Callbacks */

    public override invokeCallback(action: string, invoker: HTMLElement): void {
        switch (action) {
            case "close":
                this.close();
                break;
            case "dismiss":
                this.dismiss();
                break;
            case "submit":
                this.submit((invoker as HTMLButtonElement).value);
                break;
            default:
                this.show();
        }
    }

    /* Rendering */

    override render() {
        const dismissButton = this.dismissable
            ? html`<gl-button
                  slot="actions"
                  variant="ghost"
                  thin
                  icon="close"
                  @click=${this._handleCloseClick}></gl-button>`
            : nothing;

        return html`<dialog
            @mousedown=${this._handleDialogMouseDown}
            @mouseup=${this._handleDialogMouseUp}
            @cancel=${this._handleDialogCancel}>
            <div part="container">
                <gl-panel icon=${ifDefined(this.icon)}>
                    <div part="title" slot="title"><slot name="title">${this.title}</slot></div>
                    ${dismissButton}
                    <slot part="body"></slot>
                    <slot part="footer" name="footer" slot="footer"></slot>
                </gl-panel>
            </div>
        </dialog>`;
    }

    @query("dialog", true)
    private _dialog!: HTMLDialogElement;

    /*
    Note: handling mouse dismissal this way ensures that the user *intentionally* closed the dialog.
    If we just used click, it's possible to "accidentally" dismiss the dialog when selecting text and
    releasing the mouse button over the backdrop. Likewise, using just mouse up or mouse down alone
    could lead to "accidental" dismissal. This technique requires the mouse down and mouse up events
    to both occur on the backdrop in order to dismiss the dialog.
    */
    private _sawMouseDown: boolean = false;
    private _handleDialogMouseDown(e: MouseEvent) {
        this._sawMouseDown = e.target === this._dialog;
    }
    private _handleDialogMouseUp(e: MouseEvent) {
        if (this._sawMouseDown && e.target === this._dialog) {
            this.dismiss("backdrop");
        }
    }
    private _handleDialogCancel(e: Event) {
        e.stopPropagation();
        e.preventDefault();
        this.dismiss("escape");
    }
    private _handleCloseClick(e: MouseEvent) {
        e.stopPropagation();
        this.dismiss("button");
    }
}

export type ConfirmOptions = {
    title?: string;
    icon?: string;
    confirmText?: string;
    confirmVariant?: string;
    cancelText?: string;
    dismissable?: boolean;
};

/** Convenience method to create a confirmation dialog, effectively replacing window.confirm */
export async function confirm(text?: string, options: ConfirmOptions = {}): Promise<boolean> {
    const p = new DeferredPromise<boolean>();

    const handleSubmit = (e: DialogSubmitEvent) => {
        if (e.value === "ok") {
            p.resolve(true);
        } else {
            p.resolve(false);
        }
    };

    const handleDismiss = (e: DialogDismissEvent) => {
        p.reject(new Error(`Dismissed by ${e.reason}`));
    };

    render(
        html`<gl-theme>
            <gl-dialog
                id="--confirm-dialog"
                size="small"
                title=${options.title ?? "Confirm"}
                icon=${ifDefined(options.icon)}
                ?dismissable=${options.dismissable}
                @--dialog-submit=${handleSubmit}
                @--dialog-dismiss=${handleDismiss}>
                <div>${text}</div>
                <gl-button-group slot="footer" align="right">
                    <gl-button
                        variant="secondary"
                        value="cancel"
                        invoke-action="submit"
                        invoke-target="--confirm-dialog">
                        ${options.cancelText ?? "Cancel"}
                    </gl-button>
                    <gl-button
                        variant=${options.confirmVariant ?? "primary"}
                        value="ok"
                        invoke-action="submit"
                        invoke-target="--confirm-dialog">
                        ${options.confirmText ?? "Ok"}
                    </gl-button>
                </gl-button-group>
            </gl-dialog>
        </gl-theme>`,
        document.body,
    );

    const dialog = document.getElementById("--confirm-dialog") as GlDialog;

    await dialog.updateComplete;

    dialog.show();

    return p;
}
