/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { DeferredPromise } from "@glimmer/common/async";
import { html, ifDefined, nothing, render } from "@glimmer/lit";
import { getFormData, type GetFormDataOptions } from "@glimmer/lit/forms";
import "./dialog";
import type { GlDialog } from "./dialog";
import { DialogDismissEvent, DialogSubmitEvent } from "./dialog.events";

export type PromptOptions = {
    label?: string;
    icon?: string;
    submitText?: string;
    submitVariant?: string;
    cancelText?: string;
    dismissable?: boolean;
    formData?: GetFormDataOptions;
};

export type PromptResult = { outcome: "submit"; formData: ReturnType<typeof getFormData> } | { outcome: "cancel" };

/** Convenience method to create a prompt dialog for asking the user for basic form data */
export async function prompt(content?: unknown, options: PromptOptions = {}): Promise<PromptResult> {
    const p = new DeferredPromise<PromptResult>();

    const handleDialogSubmit = (e: DialogSubmitEvent) => {
        switch (e.value) {
            case "submit":
                // Prevent closing if the form isn't valid, handleFormSubmit will close the dialog if needed.
                e.preventDefault();
                (document.getElementById("--prompt-dialog-form") as HTMLFormElement).requestSubmit();
                return;
            case "cancel":
                p.resolve({ outcome: "cancel" });
                p.reject(new Error(`Dismissed by ${e.value}`));
                return;
        }
    };

    const handleFormSubmit = (e: SubmitEvent) => {
        e.preventDefault();
        const form = e.target as HTMLFormElement;
        const formData = getFormData(form, options.formData);
        p.resolve({ outcome: "submit", formData });
    };

    const handleDismiss = (e: DialogDismissEvent) => {
        p.reject(new Error(`Dismissed by ${e.reason}`));
    };

    let container = document.getElementById("--prompt-dialog-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "--prompt-dialog-container";
        document.body.appendChild(container);
    }

    render(
        html`
            <gl-theme>
                <gl-dialog
                    id="--prompt-dialog"
                    size="small"
                    label=${options.label ?? "Prompt"}
                    icon=${ifDefined(options.icon)}
                    ?dismissable=${options.dismissable}
                    @--dialog-submit=${handleDialogSubmit}
                    @--dialog-dismiss=${handleDismiss}>
                    <form id="--prompt-dialog-form" @submit=${handleFormSubmit}>
                        <gl-stack>${content}</gl-stack>
                    </form>
                    <gl-button-group slot="footer" align="right">
                        <gl-button
                            variant="secondary"
                            value="cancel"
                            invoke-action="submit"
                            invoke-target="--prompt-dialog">
                            ${options.cancelText ?? "Cancel"}
                        </gl-button>
                        <gl-button
                            variant=${options.submitVariant ?? "primary"}
                            value="submit"
                            invoke-action="submit"
                            invoke-target="--prompt-dialog">
                            ${options.submitText ?? "Submit"}
                        </gl-button>
                    </gl-button-group>
                </gl-dialog>
            </gl-theme>
        </div>`,
        container,
    );

    p.finally(() => {
        render(nothing, container);
    });

    const dialog = document.getElementById("--prompt-dialog") as GlDialog;

    await dialog.updateComplete;

    dialog.show();

    return p;
}
