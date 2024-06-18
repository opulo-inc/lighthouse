/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { GlimmerElement } from "@glimmer/elements/base";
import { attribute, booleanAttribute, element, html, ifDefined, query, type PropertyValueMap } from "@glimmer/lit";
import { IsInvokable } from "@glimmer/lit/invokers";
import styles from "./dialog.styles";

type DimissReason = "backdrop" | "button" | "escape" | "other";

export class DialogDismissEvent extends Event {
    constructor(public readonly reason: DimissReason) {
        super("--dialog-dismiss", { bubbles: true, cancelable: true, composed: true });
    }
}

/**
 *
 * A wrapper over <dialog>, a modal overlay.
 *
 * References:
 * - https://primer.style/components/dialog
 */
@element
export class GlDialog extends IsInvokable(GlimmerElement) {
    static override styles = [...GlimmerElement.styles, styles];

    @attribute({ reflect: false })
    override title: string = "Dialog";

    @attribute({ reflect: false })
    icon: string | undefined;

    @booleanAttribute()
    dismissable: boolean = false;

    @attribute()
    size: "small" | "medium" | "large" = "medium";

    @attribute()
    placement: "left" | "center" | "right" | undefined;

    public show() {
        this._dialog.showModal();
    }

    public close() {
        this._dialog.close();
    }

    public dismiss(reason: DimissReason = "other") {
        if (!this.dismissable) {
            return;
        }

        const shouldClose = this.dispatchEvent(new DialogDismissEvent(reason));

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
            case "dimiss":
                this.dismiss();
                break;
            default:
                this.show();
        }
    }

    /* Rendering */

    override render() {
        return html`<dialog
            @mousedown=${this._handleDialogMouseDown}
            @mouseup=${this._handleDialogMouseUp}
            @keydown=${this._handleDialogKeyDown}>
            <div part="container">
                <gl-panel icon=${ifDefined(this.icon)}>
                    <div part="title" slot="title"><slot name="title">${this.title}</slot></div>
                    <gl-button
                        slot="actions"
                        variant="ghost"
                        thin
                        icon="close"
                        @click=${this._handleCloseClick}></gl-button>
                    <slot part="body"></slot>
                    <slot part="footer" name="footer" slot="footer"></slot>
                </gl-panel>
            </div>
        </dialog>`;
    }

    protected override firstUpdated(_changedProperties: PropertyValueMap<any> | Map<PropertyKey, unknown>): void {
        // this.show();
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

    private _handleDialogKeyDown(e: KeyboardEvent) {
        if (e.key === "Escape") {
            e.stopPropagation();
            e.preventDefault();
            this.dismiss("escape");
        }
    }

    private _handleCloseClick(e: MouseEvent) {
        e.stopPropagation();
        this.dismiss("button");
    }
}
