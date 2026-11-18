/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import "@glimmer/dogfood/components/host-error";
import "@glimmer/dogfood/settings";
import type { DfSettings } from "@glimmer/dogfood/settings";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { confirm, GlimmerElement, GlMenu } from "@glimmer/elements";
import { css, element, html, query } from "@glimmer/lit";

import type { Check } from "./schema";
import { actions, selectors, store } from "./store";

@element
export class PfBasicSettings extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        css`
            gl-menu {
                width: 100%;

                gl-menu-item {
                    --bg-selected: var(--color-violet-400);
                    width: 100%;
                }
            }
        `,
    ];

    @watch(store.leaves.versions)
    accessor _versions!: Check["versions"];

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(selectors.isBusy)
    accessor _isBusy!: boolean;

    @watch(selectors.result)
    accessor _result!: (typeof selectors)["result"];

    private _buttons = defineButtons(
        {
            save: {
                action: async () => await this._settingsForm.save(),
                variant: "secondary",
            },
            confirm: {
                action: async () => {
                    await this._settingsForm.save();
                    await actions.confirm();
                },
                variant: "success",
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    @query("df-settings")
    private _settingsForm!: DfSettings;

    protected override render(): unknown {
        const { _state, _buttons, _isBusy, _versions } = this;
        let content = html`<p>unknown</p>`;

        const versionSelector = html`<gl-field
            label="Hardware version"
            caption="Updates settings with default values for the selected hardware version"
            ?inert=${_isBusy}
            @change=${this._handleSelectVersion}>
            <gl-menu horizontal tabindex="0">
                ${_versions.map(
                    (version) => html`<gl-menu-item value="${version}">${version.replace("_", ".")}</gl-menu-item>`,
                )}
            </gl-menu>
        </gl-field>`;

        const settingsForm = html`<df-settings layout="step" is-initial>${versionSelector}</df-settings>`;

        switch (_state) {
            case "initial":
                content = html`<p>initializing...</p>`;
                break;
            case "pending":
                content = html`${settingsForm} ${_buttons.save()} ${_buttons.confirm()}`;
                break;
            case "done":
                content = html`<p>Done!</p>`;
                break;
        }

        return html`<df-step-layout label="Basic settings"> ${content} ${_buttons.cancelAndBusy()} </df-step-layout>`;
    }

    private async _handleSelectVersion(e: Event) {
        const selected = (e.target as GlMenu)?.selected;
        if (!selected) {
            return;
        }
        if (!(await confirm("this will overwrite your existing settings, are you sure?"))) {
            return;
        }
        await actions.selectVersion(selected);
    }
}
