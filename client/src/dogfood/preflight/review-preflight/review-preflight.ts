/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlDialog, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html } from "@glimmer/lit";

import { Buttons } from "../components/buttons";
import "../components/camera-preview";
import { baseStepStyles } from "../components/step-layout";

import Formatters from "@glimmer/dogfood/common/formatters";
import { store, type ConfirmedBoardSummary, type ConfirmedFeederSummary } from "./store";

@element
export class DfReviewPreflight extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        tableStyles,
        css`
            table {
                tr {
                    .xy,
                    .xyz,
                    .xy {
                        width: 30ch;
                    }
                    .actions {
                        width: 15ch;
                    }

                    code {
                        display: block;
                        + code {
                            color: var(--color-emerald-600);
                        }
                    }
                }
            }

            gl-dialog::part(container) {
                height: 80vh;
            }
        `,
    ];

    private _state = useSelector(
        this,
        store.select(({ boards, feeders }) => ({
            boards,
            feeders,
        })),
    );

    private _buttons = new Buttons(this, store, {
        confirm: {
            name: "start flight",
            action: "confirm",
            variant: "success",
        },
        park: {
            name: "park",
            action: "moveToPark",
            variant: "accent",
        },
    });

    protected override render(): unknown {
        const { boards, feeders } = this._state.get();
        const buttons = this._buttons.render;

        return html`
            <df-step-layout title="Review">
                <p>
                    Preflight complete, review feeder and fiducial positions and click <strong>start flight</strong> to
                    begin the job.
                </p>
                <table class="is-full-width" @--button-click=${this._handleButtonClick}>
                    ${this._renderFeedersTable(feeders)} ${this._renderBoardsTable(boards)}
                </table>
                ${buttons({ park: true, confirm: true })}
                <gl-dialog dismissable size="large" title="Top view">
                    <df-camera-preview show-top></df-camera-preview>
                </gl-dialog>
            </df-step-layout>
        `;
    }

    private _renderFeedersTable(feeders: Record<string, ConfirmedFeederSummary>) {
        return html` <tbody>
            <tr>
                <th class="name" scope="rowgroup">Feeder</th>
                <th class="part" scope="rowgroup">Part</th>
                <th class="nozzle" scope="rowgroup" align="right">Nozzle</th>
                <th class="xyz" scope="rowgroup" align="right">Pick XYZ</th>
                <th class="actions" scope="rowgroup" align="right"></th>
            </tr>
            ${Object.values(feeders).map(({ name, part, nozzle, position: [x, y, z] }) => {
                return html`<tr>
                    <td>${name}</td>
                    <td>${part}</td>
                    <td align="right">${nozzle}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}, ${Formatters.mm(y)}, ${Formatters.mm(z)}</code>
                    </td>
                    <td align="right">
                        <gl-button
                            name="moveNozzleToFeeder"
                            title="Move ${nozzle} nozzle to feeder"
                            data-feeder-name=${name}
                            data-nozzle=${nozzle}
                            action
                            variant=${nozzle == "left" ? "primary" : "accent"}
                            icon="distance"></gl-button>
                    </td>
                </tr>`;
            })}
        </tbody>`;
    }

    private _renderBoardsTable(boards: Record<string, ConfirmedBoardSummary>) {
        return Object.values(boards).map((board) => this._renderBoardTable(board));
    }

    private _renderBoardTable({
        name,
        calculated_position: [x, y],
        calculated_rotation,
        fiducials,
        placements,
    }: ConfirmedBoardSummary) {
        return html`
            <tbody>
                <tr>
                    <th class="name" scope="rowgroup" colspan="3">Board</th>
                    <th class="xyr" scope="rowgroup" align="right">Machine XY°</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                <tr>
                    <td colspan="3">${name}</td>
                    <td align="right">
                        <code>
                            ${Formatters.mm(x)}, ${Formatters.mm(y)}, ${Formatters.degrees(calculated_rotation)}°
                        </code>
                    </td>
                    <td></td>
                </tr>
            </tbody>
            ${this._renderFiducialsTable(name, fiducials)} ${this._renderPlacementsTable(name, placements)}
        `;
    }

    private _renderFiducialsTable(boardName: string, fiducials: ConfirmedBoardSummary["fiducials"]) {
        return html`
            <tbody>
                <tr>
                    <th class="name" scope="rowgroup" colspan="2">Fiducial</th>
                    <th class="xy" scope="rowgroup" align="right">Board XY</th>
                    <th class="xy" scope="rowgroup" align="right">Machine XY</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                ${Object.values(fiducials).map(
                    ({
                        name,
                        board_position: [bx, by],
                        measured_position: [mx, my],
                        calculated_position: [x, y],
                    }) => html`
                        <tr>
                            <td colspan="2">${name}</td>
                            <td align="right">
                                <code>${Formatters.mm(bx)}, ${Formatters.mm(by)}</code>
                            </td>
                            <td align="right">
                                <code>${Formatters.mm(x)}, ${Formatters.mm(y)}</code>
                                <code>${Formatters.mm(mx)}, ${Formatters.mm(my)}</code>
                            </td>
                            <td align="right">
                                <gl-button
                                    name="moveHeadToFiducial"
                                    title="Move head to fiducial"
                                    data-board-name=${boardName}
                                    data-fiducial-name=${name}
                                    action
                                    icon="filter_center_focus"></gl-button>
                                <gl-button
                                    name="moveNozzleToFiducial"
                                    title="Move left nozzle to fiducial"
                                    data-nozzle="left"
                                    data-board-name=${boardName}
                                    data-fiducial-name=${name}
                                    action
                                    icon="distance"></gl-button>
                                <gl-button
                                    name="moveNozzleToFiducial"
                                    title="Move right nozzle to fiducial"
                                    data-nozzle="right"
                                    data-board-name=${boardName}
                                    data-fiducial-name=${name}
                                    variant="accent"
                                    action
                                    icon="distance"></gl-button>
                            </td>
                        </tr>
                    `,
                )}
            </tbody>
        `;
    }

    private _renderPlacementsTable(boardName: string, placements: ConfirmedBoardSummary["placements"]) {
        return html`
            <tbody>
                <tr>
                    <th class="name" scope="rowgroup">Placement</th>
                    <th class="part" scope="rowgroup">Part</th>
                    <th class="xyr" scope="rowgroup" align="right">Board XY°</th>
                    <th class="xyr" scope="rowgroup" align="right">Machine XY°</th>
                    <th class="actions" scope="rowgroup" align="right"></th>
                </tr>
                ${Object.values(placements).map(
                    ({
                        name,
                        part_name,
                        board_position: [bx, by],
                        board_rotation: br,
                        calculated_position: [x, y],
                        calculated_rotation: r,
                    }) => html`
                        <tr>
                            <td>${name}</td>
                            <td>${part_name}</td>
                            <td align="right">
                                <code>${Formatters.mm(bx)}, ${Formatters.mm(by)}, ${Formatters.degrees(br)}°</code>
                            </td>
                            <td align="right">
                                <code>${Formatters.mm(x)}, ${Formatters.mm(y)}, ${Formatters.degrees(r)}°</code>
                            </td>
                            <td align="right">
                                <gl-button
                                    name="moveHeadToPlacement"
                                    title="Move head to placement"
                                    data-board-name=${boardName}
                                    data-placement-name=${name}
                                    action
                                    icon="filter_center_focus"></gl-button>
                                <gl-button
                                    name="moveNozzleToPlacement"
                                    title="Move left nozzle to placement"
                                    data-nozzle="left"
                                    data-board-name=${boardName}
                                    data-placement-name=${name}
                                    action
                                    icon="distance"></gl-button>
                                <gl-button
                                    name="moveNozzleToPlacement"
                                    title="Move right nozzle to placement"
                                    data-nozzle="right"
                                    data-board-name=${boardName}
                                    data-placement-name=${name}
                                    variant="accent"
                                    action
                                    icon="distance"></gl-button>
                            </td>
                        </tr>
                    `,
                )}
            </tbody>
        `;
    }

    private async _handleButtonClick({ source }: ButtonClickEvent) {
        const action = source.name;
        const { nozzle, feederName, boardName, fiducialName, placementName } = source.dataset;

        switch (action) {
            case "moveNozzleToFeeder":
                if (!nozzle || !feederName) return;
                return await store.get().moveNozzleToFeeder(nozzle, feederName);

            case "moveHeadToFiducial":
                if (!boardName || !fiducialName) return;
                this._showTopCameraDialog();
                return await store.get().moveHeadToFiducial(boardName, fiducialName);

            case "moveNozzleToFiducial":
                if (!nozzle || !boardName || !fiducialName) return;
                return await store.get().moveNozzleToFiducial(nozzle, boardName, fiducialName);

            case "moveHeadToPlacement":
                if (!boardName || !placementName) return;
                this._showTopCameraDialog();
                return await store.get().moveHeadToPlacement(boardName, placementName);

            case "moveNozzleToPlacement":
                if (!nozzle || !boardName || !placementName) return;
                return await store.get().moveNozzleToPlacement(nozzle, boardName, placementName);
        }

        console.warn("did not handle event", source);
    }

    private _showTopCameraDialog() {
        this.shadowRoot?.querySelector<GlDialog>("gl-dialog")?.show();
    }
}
