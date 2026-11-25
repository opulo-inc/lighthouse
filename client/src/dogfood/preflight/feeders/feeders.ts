/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import { actions as photonActions } from "@glimmer/dogfood/feeders/photon/store";
import { actions as feedersActions, store as feedersStore, type Feeder } from "@glimmer/dogfood/feeders/store";
import { actions as stripActions } from "@glimmer/dogfood/feeders/strip/store";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { ButtonClickEvent, GlimmerElement, confirm } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { element, html, nothing } from "@glimmer/lit";

import { mapValues } from "@glimmer/common/object";
import { store as jobStore, type Part } from "@glimmer/dogfood/job/store";
import { actions, isBusy, store, type Flow } from "./store";

function getPartsFeeders(parts: Part[], feeders: Feeder[]) {
    const partsByName = Object.fromEntries(parts.map((p) => [p.name, p]));
    const partFeeders: Record<string, Feeder[]> = mapValues(partsByName, (part) => []);

    for (const feeder of feeders) {
        if (!feeder.is_ready || !feeder.part) {
            continue;
        }

        const part = partsByName[feeder.part] ?? null;
        if (!part) {
            continue;
        }

        partFeeders[part.name]?.push(feeder);
    }

    return partFeeders;
}

function statusBadge({ cls, title, text, variant }: { text: string; cls?: string; title?: string; variant?: string }) {
    return html`<gl-badge class="status ${cls}" variant=${variant ?? "primary"} pill title=${title ?? text}>
        <span>${text}</span>
    </gl-badge>`;
}

@element
export class PfFeeders extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, baseStepStyles, tableStyles];

    @watch(store.select((flow) => flow))
    accessor _flow!: Flow;

    @watch(feedersStore.leaves.feeders)
    accessor _feeders!: Feeder[];

    @watch(jobStore.leaves.parts)
    accessor _parts!: Part[];

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            confirm: {
                variant: "success",
                action: actions.confirm,
            },
            confirmIncomplete: {
                variant: "primary",
                label: "Confirm",
                action: async () => {
                    return await confirm(
                        "Some parts do not have valid feeders, placements using those parts will be skipped. Do you want to continue?",
                    );
                },
            },
            noFeeders: {
                variant: "danger",
                label: "No feeders",
                action: async () => {},
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    protected override render() {
        const { _parts, _feeders, _buttons, _flow } = this;
        const { state, current_feeder } = _flow;

        if (state == "initial" || state == "done") {
            return nothing;
        }

        if (state == "checking_feeder") {
            const feeder = _feeders.find((f) => f.name == current_feeder);
            if (!feeder) {
                return html`<p>No feeder named ${current_feeder}</p>`;
            }

            switch (feeder.type) {
                case "photon":
                    return html`<df-setup-photon-feeder></df-setup-photon-feeder>`;
                case "strip":
                    return html`<df-setup-strip-feeder></df-setup-strip-feeder>`;
            }
        }

        const partsFeeders = getPartsFeeders(_parts, _feeders);

        const incompleteParts = _parts.filter((part) => !partsFeeders[part.name]?.length);
        const isAllIncomplete = incompleteParts.length === _parts.length;
        const isAnyIncomplete = incompleteParts.length > 0;

        const confirmButton = isAllIncomplete
            ? _buttons.noFeeders(false)
            : isAnyIncomplete
              ? _buttons.confirmIncomplete()
              : _buttons.confirm();

        return html`<df-step-layout label="Check feeders">
            ${_buttons.cancelAndBusy()} ${confirmButton}
            <gl-stack> ${this._renderFeedersTable(_feeders)} ${this._renderPartsTable(_parts, partsFeeders)} </gl-stack>
        </df-step-layout> `;
    }

    private _renderFeedersTable(feeders: Feeder[]) {
        /* TODO: This duplicates a lot of code from setup-job and review */

        const rows = feeders.map(
            ({
                type,
                is_enabled,
                name,
                part,
                nozzle,
                position,
                rotation,
                is_configured,
                is_confirmed,
                is_exhausted,
                is_ready,
            }) => {
                const [x, y, z] = position?.map((v) => Formatters.mm(v)) ?? ["-", "-", "-"];

                let status: any = nothing;

                if (!is_enabled) {
                    status = statusBadge({ variant: "secondary", cls: "disabled", text: "disabled" });
                } else if (is_ready) {
                    status = statusBadge({ variant: "success", cls: "ready", text: "ready to go" });
                } else if (is_configured && is_exhausted) {
                    status = statusBadge({ variant: "danger", cls: "exhausted", text: "exhausted" });
                } else if (is_configured) {
                    status = statusBadge({
                        variant: "primary",
                        cls: "configured",
                        title: "configured, not confirmed",
                        text: "configured",
                    });
                } else {
                    status = statusBadge({ variant: "danger", cls: "not-configured", text: "not configured" });
                }

                const quickConfirm = is_ready
                    ? { variant: "success", title: "Feeder confirmed", icon: "check_circle", disabled: true }
                    : is_configured && is_enabled
                      ? { variant: "success", title: "Quick confirm feeder", icon: "done", disabled: false }
                      : {
                            variant: "danger",
                            title: "Feeder not configured, can not quick confirm",
                            icon: "check_indeterminate_small",
                            disabled: true,
                        };

                return html`<tr>
                    <td>${type}</td>
                    <td class="grow">${name}</td>
                    <td align="right" class="ref">${part ?? "-"}</td>
                    <td align="right">${nozzle}</td>
                    <td align="right"><code>${x}, ${y}, ${z} mm ${Formatters.degrees(rotation)}°</code></td>
                    <td align="right">
                        <span>${status}</span>
                    </td>
                    <td align="right">
                        <gl-button
                            title="Enable/disable feeder"
                            data-feeder-type="${type}"
                            data-feeder-name="${name}"
                            name="enabled"
                            toggle
                            icon="toggle_off"
                            checked-icon="toggle_on"
                            ?checked=${is_enabled}></gl-button>
                        <gl-button
                            title="Setup feeder"
                            data-feeder-type="${type}"
                            data-feeder-name="${name}"
                            name="setup"
                            action
                            icon="tune"></gl-button>
                        <gl-button
                            variant=${quickConfirm.variant}
                            title=${quickConfirm.title}
                            data-feeder-type="${type}"
                            data-feeder-name="${name}"
                            name="confirm"
                            action
                            icon=${quickConfirm.icon}
                            ?disabled=${quickConfirm.disabled}></gl-button>
                    </td>
                </tr>`;
            },
        );

        return html`<div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns" @--button-click=${this._handleFeederAction}>
                <caption>
                    Feeders
                </caption>
                <thead>
                    <tr>
                        <th>Type</th>
                        <th class="grow">Name</th>
                        <th align="right">Part</th>
                        <th align="right">Nozzle</th>
                        <th align="right">Position</th>
                        <th align="right">Status</th>
                        <th align="right">
                            <gl-button
                                variant="success"
                                title="Quick confirm all configured feeders"
                                name="confirm_all"
                                action
                                icon="done_all"></gl-button>
                        </th>
                    </tr>
                </thead>
                <tbody>
                    ${rows}
                </tbody>
            </table>
        </div>`;
    }

    private _handleFeederAction = async (e: ButtonClickEvent) => {
        const {
            source: {
                name: action,
                dataset: { feederType, feederName },
                checked,
            },
        } = e;

        if (action == "confirm_all") {
            await feedersActions.confirmAllConfigured();
            return;
        }

        if (!feederType || !feederName || !action) {
            return;
        }

        if (action === "setup") {
            await actions.startCheckingFeeder(feederName);
            return;
        }

        let feederActions;
        switch (feederType) {
            case "photon":
                feederActions = photonActions;
                break;
            case "strip":
                feederActions = stripActions;
                break;
            default:
                throw new Error(`Unknown feeder type: ${feederType}`);
        }

        switch (action) {
            case "enabled":
                await feederActions.setEnabled(feederName, checked);
                return;
            case "confirm":
                await feederActions.confirm(feederName);
                return;
            default:
                throw new Error(`Unknown action: ${action}`);
        }
    };

    private _renderPartsTable(parts: Part[], partsFeeders: Record<string, Feeder[]>) {
        const rows = parts.map(({ name }) => {
            const numFeeders = partsFeeders[name]?.length ?? 0;

            return html`<tr class="part">
                <td>${name}</td>
                <td class="grow status" align="right">
                    <span
                        >${numFeeders > 0
                            ? statusBadge({ variant: "success", text: `${numFeeders} feeders` })
                            : statusBadge({ variant: "danger", text: `No feeders` })}
                    </span>
                </td>
            </tr>`;
        });

        return html`<table class="is-full-width">
            <caption>
                Parts
            </caption>
            <thead>
                <tr>
                    <th>Name</th>
                    <th class="grow" align="right"></th>
                </tr>
            </thead>
            <tbody>
                ${rows}
            </tbody>
        </table>`;
    }
}
