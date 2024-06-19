/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "@glimmer/common/async";
import { html, ifDefined, render } from "@glimmer/lit";
import "./dialog";
import type { GlDialog } from "./dialog";
import { DialogDismissEvent, DialogSubmitEvent } from "./dialog.events";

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
