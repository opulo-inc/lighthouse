/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { classMap, element, html } from "@glimmer/lit";

import Formatters from "../common/formatters";
import { actions as appActions } from "../stores/app";
import type { Board, Feeder, Part } from "./schema";
import { actions, store } from "./store";

@element
export class DfSetupJob extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, tableStyles];

    @watch(store.leaves.parts)
    accessor _parts!: Part[];

    @watch(store.leaves.feeders)
    accessor _feeders!: Feeder[];

    @watch(store.leaves.boards)
    accessor _boards!: Board[];

    override render() {
        const { _parts, _feeders, _boards } = this;

        const partsTable = this._renderPartsTable(_parts);
        const feedersTable = this._renderFeedersTable(_feeders);
        const boardTables = _boards.map((board) => this._renderBoardTable(board));

        return html`<gl-tab-group>
            <gl-workbench-header>
                <span slot="title">Job</span>
                <gl-tabnav slot="tabs">
                    <gl-tabnav-item value="placements" selected icon="my_location">Placements</gl-tabnav-item>
                    <gl-tabnav-item value="feeders" icon="measuring_tape">Feeders</gl-tabnav-item>
                    <gl-tabnav-item value="parts" icon="memory">Parts</gl-tabnav-item>
                </gl-tabnav>
                <gl-button slot="actions" variant="danger" icon="list_alt_check" @click=${this._handleStartFlightClick}>
                    Start Flight
                </gl-button>
                <gl-button slot="actions" variant="primary" icon="refresh" @click=${this._handleReloadConfigClick}>
                    Reload Config
                </gl-button>
                <gl-button
                    slot="actions"
                    variant="accent"
                    icon="list_alt_check"
                    @click=${this._handleStartPreflightClick}>
                    Start Preflight
                </gl-button>
            </gl-workbench-header>
            <gl-tab-panel name="placements">
                <gl-stack grow="1" padding="3" spacing="5"> ${boardTables} </gl-stack>
            </gl-tab-panel>
            <gl-tab-panel name="feeders">
                <gl-stack grow="1" padding="3" spacing="2"> ${feedersTable} </gl-stack>
            </gl-tab-panel>
            <gl-tab-panel name="parts">
                <gl-stack grow="1" padding="3" spacing="2"> ${partsTable}</gl-stack>
            </gl-tab-panel>
        </gl-tab-group>`;
    }

    private _handleReloadConfigClick = async () => {
        await appActions.reloadConfig();
    };

    private _handleStartPreflightClick = async () => {
        await appActions.startPreflight();
    };

    private _handleStartFlightClick = async () => {
        await appActions.internalDirectStartFlight();
    };

    private _renderBoardTable(board: Board) {
        const {
            name,
            is_enabled,
            rotation,
            position: [x, y],
        } = board;

        return html`<table class="is-full-width" @--button-click=${this._handlePlacementsAction}>
            <tbody>
                <tr>
                    <th scope="rowgroup" colspan="5">Board</th>
                    <th scope="rowgroup" align="right">X</th>
                    <th scope="rowgroup" align="right">Y</th>
                    <th scope="rowgroup" align="right">Rotation</th>
                    <th scope="rowgroup" align="right">Enabled</th>
                </tr>
                <tr
                    class=${classMap({
                        board: true,
                        "status-active": is_enabled,
                        "status-inactive": !is_enabled,
                    })}>
                    <td colspan="5">${name}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.degrees(rotation)}°</code>
                    </td>
                    <td align="right">
                        <gl-button
                            data-board-name="${name}"
                            name="board.enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${is_enabled}></gl-button>
                    </td>
                </tr>
            </tbody>
            ${this._renderFiducialRows(board)} ${this._renderPlacementRows(board)}
        </table>`;
    }

    private _renderFiducialRows({ name: board_name, is_enabled: is_board_enabled, fiducials }: Board) {
        const rows = fiducials.map(({ name, is_enabled, position: [x, y], diameter }, index) => {
            return html`<tr
                class=${classMap({ fiducial: true, "status-active": is_enabled, "status-inactive": !is_enabled })}>
                <td>${index + 1}</td>
                <td colspan="4">${name}</td>
                <td align="right">
                    <code>${Formatters.mm(x)}</code>
                </td>
                <td align="right">
                    <code>${Formatters.mm(y)}</code>
                </td>
                <td align="right">
                    <code>${Formatters.mm(diameter)}</code>
                </td>
                <td align="right">
                    <gl-button
                        data-board-name="${board_name}"
                        data-fiducial-name="${name}"
                        name="fiducial.enabled"
                        toggle
                        icon="check_box_outline_blank"
                        checked-icon="check"
                        ?checked=${is_enabled}
                        ?disabled=${!is_board_enabled}></gl-button>
                </td>
            </tr> `;
        });

        return html`
            <tbody>
                <tr>
                    <th scope="rowgroup">#</th>
                    <th scope="rowgroup" colspan="4">Fiducial</th>
                    <th scope="rowgroup" align="right">X</th>
                    <th scope="rowgroup" align="right">Y</th>
                    <th scope="rowgroup" align="right">Diameter</th>
                    <th scope="rowgroup" align="right">Enabled</th>
                </tr>
                ${rows}
            </tbody>
        `;
    }

    private _renderPlacementRows({ name: board_name, is_enabled: is_board_enabled, placements }: Board) {
        const rows = placements.map(
            ({ name, value, package: package_, part, is_enabled, position: [x, y], rotation }, index) => {
                return html`<tr
                    class=${classMap({ placement: true, "status-active": is_enabled, "status-inactive": !is_enabled })}>
                    <td>${index + 1}</td>
                    <td>${name}</td>
                    <td>${value}</td>
                    <td class="is-clipped">${package_}</td>
                    <td class="ref">${part}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.degrees(rotation)}°</code>
                    </td>
                    <td align="right">
                        <gl-button
                            data-board-name="${board_name}"
                            data-placement-name="${name}"
                            name="placement.enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${is_enabled}
                            ?disabled=${!is_board_enabled}></gl-button>
                    </td>
                </tr> `;
            },
        );

        return html`<tbody>
            <tr>
                <th scope="rowgroup">#</th>
                <th scope="rowgroup">Placement</th>
                <th scope="rowgroup">Value</th>
                <th scope="rowgroup">Package</th>
                <th scope="rowgroup">Part</th>
                <th scope="rowgroup" align="right">X</th>
                <th scope="rowgroup" align="right">Y</th>
                <th scope="rowgroup" align="right">Rotation</th>
                <th scope="rowgroup" align="right">Enabled</th>
            </tr>
            ${rows}
        </tbody> `;
    }

    private async _handlePlacementsAction({ source: { name: action, dataset, checked } }: ButtonClickEvent) {
        switch (action) {
            case "board.enabled":
                {
                    const { boardName } = dataset;
                    if (!boardName) return;
                    await actions.setBoardEnabled(boardName, checked);
                }
                break;
            case "fiducial.enabled":
                {
                    const { boardName, fiducialName } = dataset;
                    if (!boardName || !fiducialName) return;
                    await actions.setFiducialEnabled(boardName, fiducialName, checked);
                }
                break;
            case "placement.enabled":
                {
                    const { boardName, placementName } = dataset;
                    if (!boardName || !placementName) return;
                    await actions.setPlacementEnabled(boardName, placementName, checked);
                }
                break;
            default:
                console.error("unknown action", { action, dataset });
        }
    }

    private _renderFeedersTable(feeders: Feeder[]) {
        const rows = feeders.map(
            ({
                is_enabled,
                name,
                photon_address,
                part,
                nozzle,
                rotation_in_tape,
                feed_distance_mm,
                pick_position: pick_xyz,
            }) => {
                const [x, y, z] = pick_xyz?.map((v) => Formatters.mm(v)) ?? ["-", "-", "-"];

                return html`<tr
                    class=${classMap({
                        feeder: true,
                        "status-active": is_enabled,
                        "status-inactive": !is_enabled,
                    })}>
                    <td>${name}</td>
                    <td>${photon_address}</td>
                    <td class="ref">${part ?? "-"}</td>
                    <td>${nozzle ?? "-"}</td>
                    <td align="right">${Formatters.mm(feed_distance_mm)} mm</td>
                    <td align="right">${Formatters.degrees(rotation_in_tape)}°</td>
                    <td align="right">${x}</td>
                    <td align="right">${y}</td>
                    <td align="right">${z}</td>
                    <td align="right">
                        <gl-button
                            data-feeder-name="${name}"
                            name="enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${is_enabled}></gl-button>
                    </td>
                </tr>`;
            },
        );
        return html`<table class="is-full-width" @--button-click=${this._handleFeederAction}>
            <thead>
                <tr>
                    <th>Name</th>
                    <th>Address</th>
                    <th>Part</th>
                    <th>Nozzle</th>
                    <th align="right">Feed distance</th>
                    <th align="right">Part rotation in tape</th>
                    <th align="right">X</th>
                    <th align="right">Y</th>
                    <th align="right">Z</th>
                    <th align="right">Enabled</th>
                </tr>
            </thead>
            <tbody>
                ${rows}
            </tbody>
        </table>`;
    }

    private _handleFeederAction = async (e: ButtonClickEvent) => {
        const {
            source: {
                name: action,
                dataset: { feederName },
                checked,
            },
        } = e;
        if (!feederName || !action) {
            return;
        }
        await actions.setFeederEnabled(feederName, checked);
    };

    private _renderPartsTable(parts: Part[]) {
        const rows = parts.map(
            ({ name, size, thickness, light_sensitivity, use_visual_align, nozzle, rotation_in_tape }) => {
                return html`<tr class="part">
                    <td>${name}</td>
                    <td align="right">${size} mm</td>
                    <td align="right">${thickness} mm</td>
                    <td align="right">${light_sensitivity}</td>
                    <td align="right">${use_visual_align}</td>
                    <td align="right">${nozzle}</td>
                    <td align="right">${rotation_in_tape}°</td>
                </tr>`;
            },
        );

        return html`<table class="is-full-width">
            <thead>
                <tr>
                    <th>Name</th>
                    <th align="right">Size</th>
                    <th align="right">Thickness</th>
                    <th align="right">Light sensitivity</th>
                    <th align="right">Vision</th>
                    <th align="right">Nozzle</th>
                    <th align="right">Rotation</th>
                </tr>
            </thead>
            <tbody>
                ${rows}
            </tbody>
        </table>`;
    }
}
