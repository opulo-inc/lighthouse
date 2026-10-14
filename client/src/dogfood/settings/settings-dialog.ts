/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/elements";
import { GlDialog, GlimmerElement } from "@glimmer/elements";
import { css, element, html, query } from "@glimmer/lit";
import "../components/host-error";
import { isMutating, store, type ApplyResult } from "./store";

@element
export class DfSettingsDialog extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        css`
            gl-dialog {
                gl-icon.big {
                    font-size: var(--font-size-2xl);
                }
            }
        `,
    ];

    @watch(isMutating)
    accessor _isMutating!: boolean;

    @watch(store.leaves.apply_result)
    accessor _applyResult!: ApplyResult | null;

    @query("gl-dialog")
    dialog!: GlDialog;

    show() {
        this.dialog.show();
    }

    override render() {
        const { _isMutating, _applyResult } = this;
        const err = _applyResult?.error;

        return html` <gl-dialog id="dialog" size="${err ? "large" : "small"}">
            <gl-center grow>
                <gl-stack align-items="center" ?hidden=${!_isMutating}>
                    <gl-icon class="big" spin optical-size="xl"></gl-icon>
                    <p>Saving settings...</p>
                </gl-stack>
                <gl-stack align-items="center" ?hidden=${!!_isMutating}>
                    ${!err
                        ? html`<p>Settings have been saved.</p>`
                        : html`<p>
                                  Error saving settings, this is usually because of incorrect port or camera device
                                  configuration. Double check and try again.
                              </p>
                              <gl-host-error-details .error=${err}></gl-host-error-details>`}
                    <gl-button ?disabled=${_isMutating} invoke-action="close" invoke-target="dialog"> OK </gl-button>
                </gl-stack>
            </gl-center>
        </gl-dialog>`;
    }
}
