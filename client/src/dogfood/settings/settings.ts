/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/elements";
import { confirm, GlimmerElement, type ButtonClickEvent } from "@glimmer/elements";
import { attribute, booleanAttribute, element, html, ifDefined, query } from "@glimmer/lit";
import "@glimmer/workbenches/base";
import "../components/cameras";
import "../components/host-error";
import { actions as appActions } from "../stores/app";
import formStyles from "./forms.styles";
import styles from "./settings.styles";
import { actions, isBusy, store, type ApplyActions, type SimplifiedSettings } from "./store";

import { formToSimplifiedSettings, Templates } from "./forms";
import "./settings-dialog";
import type { DfSettingsDialog } from "./settings-dialog";

@element
export class DfSettings extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, formStyles, styles];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    @watch(store.leaves.settings)
    accessor _settings!: SimplifiedSettings;

    @watch(store.leaves.pending_apply_actions)
    accessor _pendingApplyActions!: ApplyActions | null;

    @attribute()
    layout: "workbench" | "step" = "workbench";

    @booleanAttribute()
    isInitial: boolean = false;

    override render() {
        const { layout, _settings, _isBusy } = this;

        const tabNav = (slot: string | undefined = undefined) =>
            html`<gl-tabnav slot=${ifDefined(slot)}>
                <gl-tabnav-item value="machine" selected>Machine</gl-tabnav-item>
                <gl-tabnav-item value="top-camera">Top camera</gl-tabnav-item>
                <gl-tabnav-item value="bottom-camera">Bottom camera</gl-tabnav-item>
            </gl-tabnav>`;

        const fieldOptions = { isInitial: this.isInitial };

        const formAndTabPanels = html`
            <form @submit=${(e: Event) => e.preventDefault()} ?inert=${_isBusy}>
                <gl-tab-panel name="machine">
                    <gl-stack padding="5 2" spacing="l"> ${Templates.machineFields(_settings, fieldOptions)} </gl-stack>
                </gl-tab-panel>
                <gl-tab-panel name="top-camera">
                    <gl-stack padding="5 2" spacing="l">
                        ${Templates.topCameraFields(_settings, fieldOptions)}
                    </gl-stack>
                </gl-tab-panel>
                <gl-tab-panel name="bottom-camera">
                    <gl-stack padding="5 2" spacing="l">
                        ${Templates.bottomCameraFields(_settings, fieldOptions)}
                    </gl-stack>
                </gl-tab-panel>
            </form>
        `;

        if (layout === "step") {
            return html`<gl-tab-group>
                    <gl-stack padding="5 2" spacing="l"> <slot></slot> ${tabNav()} ${formAndTabPanels} </gl-stack>
                </gl-tab-group>
                <df-settings-dialog></df-settings-dialog>`;
        }

        return html`
            <gl-tab-group>
                <gl-workbench-header>
                    <span slot="title">Settings</span>
                    ${tabNav("tabs")}
                    <gl-button
                        slot="actions"
                        quiet
                        variant="accent"
                        icon="wand_stars"
                        @click=${this._handleSetupWizard}>
                        Setup Wizard
                    </gl-button>
                    <gl-button slot="actions" quiet variant="danger" icon="refresh" @click=${this._handleReload}>
                        Reload
                    </gl-button>
                    <gl-button slot="actions" variant="primary" icon="save" @click=${this._handleSaveButton}>
                        Save
                    </gl-button>
                </gl-workbench-header>
                ${formAndTabPanels}
            </gl-tab-group>
            <df-settings-dialog></df-settings-dialog>
        `;
    }

    @query("form")
    private _form!: HTMLFormElement;

    @query("df-settings-dialog")
    private _dialog!: DfSettingsDialog;

    private async _handleReload() {
        if (
            await confirm("Are you sure? The settings file will be reloaded from disk. Unsaved changes will be lost.")
        ) {
            await appActions.reloadConfig();
        }
    }

    public async save() {
        const { _form, _dialog } = this;

        const data = formToSimplifiedSettings(_form);

        if (!data) {
            return null;
        }

        _dialog.show();

        return await actions.saveAndApply(data);
    }

    private async _handleSaveButton(event: ButtonClickEvent) {
        return await this.save();
    }

    private async _handleSetupWizard() {
        return await appActions.startSetupWizard();
    }
}
