/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import { css, element, html, nothing } from "@glimmer/lit";

import Formatters from "@glimmer/dogfood/common/formatters";
import "../components/camera-preview";
import { baseStepStyles } from "../components/step-layout";

import tableStyles from "@glimmer/elements/table/table.styles";
import { cancelButtonDefinition, makeButtons } from "../components/buttons";
import type {
    Board,
    CalibrationInfo,
    Feeder,
    Fiducial,
    ItemView,
    Job,
    Placement,
    Review,
    ViewableItem,
    ViewableItemKey,
} from "./schema";
import { actions, store } from "./store";

@element
export class DfReviewPreflight extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        tableStyles,
        // TODO: Move this to a separate file
        css`
            .table-scroll {
                width: 100%;
                max-width: 100%;
                overflow-x: auto;
            }
            table {
                max-width: 100%;

                caption {
                    text-align: left;
                    font-size: var(--font-size-m);
                    font-weight: var(--font-weight-bold);
                    color: var(--color-primary-700);
                    border-bottom: 1px solid var(--color-primary-700);
                }

                td,
                th {
                    height: var(--input-height);
                    white-space: nowrap;
                    width: 0px;

                    padding-inline: var(--size-16);

                    &:first-child {
                        padding-inline-start: var(--size-4);
                    }
                    &:last-child {
                        padding-inline-end: var(--size-4);
                    }

                    &.flex {
                        width: auto;
                        max-width: 0px;
                        min-width: 25ch;
                        text-overflow: ellipsis;
                        overflow: hidden;
                    }
                }
            }
        `,
    ];

    @watch(store.leaves.job)
    accessor _job!: Job;

    @watch(store.leaves.state)
    accessor _state!: Review["state"];

    @watch(store.leaves.current_item)
    accessor _currentItem!: ViewableItem | null;

    @watch(store.leaves.current_item_key)
    accessor _currentItemKey!: ViewableItemKey | null;

    @watch(store.leaves.current_view)
    accessor _currentView!: ItemView | null;

    @watch(store.leaves.calibration_info)
    accessor _calibrationInfo!: CalibrationInfo;

    @watch(store.leaves.busy)
    accessor _isBusy!: boolean;

    private _buttons = makeButtons(
        {
            park: {
                action: actions.moveToPark,
            },
            parkAndReturn: {
                title: "Park & return",
                action: actions.moveToPark,
                variant: "success",
            },
            showInCamera: {
                title: "Camera",
                action: this._showInCamera,
                variant: "secondary",
            },
            showWithLeftNozzle: {
                title: "Left nozzle",
                action: this._showWithLeftNozzle,
                variant: "secondary",
            },
            showWithRightNozzle: {
                title: "Right nozzle",
                action: this._showWithRightNozzle,
                variant: "secondary",
            },
            confirm: {
                title: "Start flight",
                action: actions.confirm,
                variant: "success",
            },
            cancel: cancelButtonDefinition(actions.cancel),
        },
        () => this._isBusy,
    );

    protected override render(): unknown {
        const { _state, _buttons } = this;

        const parts = {
            initial: () => html`<p>Initializing...</p>`,
            ready: () => this._renderReady(),
            viewing_item: () => this._renderCurrentItem(),
            done: () => html`<p>Done!</p>`,
        }[_state];

        return html`
            <df-step-layout title="Review">
                ${parts()} ${_buttons.cancel()} ${_buttons.busyIndicator()}
            </df-step-layout>
        `;
    }

    private _renderReady() {
        const {
            _buttons,
            _job: { boards, feeders },
            _calibrationInfo,
        } = this;

        const calibrationTable = this._renderCalibrationTable(_calibrationInfo);
        const feedersTable = this._renderFeedersTable(feeders);
        const boardTables = boards.map((board, index) => this._renderBoardTable(board, index));

        return [
            html`<p>
                Preflight complete! Review calibration and positions and click <strong>start flight</strong> to begin
                the job.
            </p>`,
            calibrationTable,
            feedersTable,
            boardTables,
            _buttons.park(),
            _buttons.confirm(),
        ];
    }

    private _renderCalibrationTable({
        workplane_z,
        visual_home_position: [vx, vy],
        primary_nozzle_offset: [px, py, pz],
        secondary_nozzle_offset: [sx, sy, sz],
        bottom_camera_position: [bx, by, bz],
        bottom_camera_pixels_per_mm: pxmm,
    }: CalibrationInfo) {
        return html`<div class="table-scroll">
            <table class="feeders is-full-width" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Calibration
                </caption>
                <tbody>
                    <tr>
                        <td class="flex" colspan="2">Workplane Z</td>
                        <td align="right">${Formatters.mm(workplane_z)}mm</td>
                        <td align="right"></td>
                    </tr>
                    <tr>
                        <td class="flex" colspan="2">Visual home</td>
                        <td align="right">${Formatters.mm(vx)}, ${Formatters.mm(vy)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveHead"
                                title="Move camera to visual home"
                                action
                                icon="filter_center_focus"
                                data-item="visual_home"
                                data-view="head"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle to visual home"
                                action
                                variant="primary"
                                icon="distance"
                                data-item="visual_home"
                                data-view="nozzle"
                                data-nozzle-name="left"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle to visual home"
                                action
                                variant="accent"
                                icon="distance"
                                data-item="visual_home"
                                data-view="nozzle"
                                data-nozzle-name="right"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="flex" colspan="2">Left nozzle</td>
                        <td align="right">${Formatters.mm(px)}, ${Formatters.mm(py)}, ${Formatters.mm(pz)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle over bottom camera"
                                action
                                variant="primary"
                                icon="filter_center_focus"
                                data-item="bottom-camera"
                                data-view="nozzle"
                                data-nozzle-name="left"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="flex" colspan="2">Right nozzle</td>
                        <td align="right">${Formatters.mm(sx)}, ${Formatters.mm(sy)}, ${Formatters.mm(sz)}</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle over bottom camera"
                                action
                                variant="accent"
                                icon="filter_center_focus"
                                data-item="bottom-camera"
                                data-view="nozzle"
                                data-nozzle-name="right"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="flex">Bottom camera</td>
                        <td align="right">${Formatters.mm(pxmm, 2)} px/mm</td>
                        <td align="right">${Formatters.mm(bx)}, ${Formatters.mm(by)}, ${Formatters.mm(bz)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle over bottom camera"
                                action
                                variant="primary"
                                icon="distance"
                                data-item="bottom-camera"
                                data-view="nozzle"
                                data-nozzle-name="left"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle over bottom camera"
                                action
                                variant="accent"
                                icon="distance"
                                data-item="bottom-camera"
                                data-view="nozzle"
                                data-nozzle-name="right"></gl-button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>`;
    }

    private _renderFeedersTable(feeders: Feeder[]) {
        return html`<div class="table-scroll">
            <table class="feeders is-full-width" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Feeders
                </caption>
                <thead>
                    <tr>
                        <th class="index">#</th>
                        <th class="flex name">Name</th>
                        <th class="address" align="right">Address</th>
                        <th class="part" align="right">Part</th>
                        <th class="nozzle" align="right">Nozzle</th>
                        <th class="feed-distance" align="right">Feed distance</th>
                        <th class="part-rotation" align="right">Part rotation</th>
                        <th class="position" align="right">Pick position</th>
                        <th class="actions" align="right"></th>
                    </tr>
                </thead>
                <tbody>
                    ${feeders.map(
                        (
                            { name, photon_address, part, nozzle, rotation_in_tape, feed_distance_mm, pick_position },
                            index,
                        ) => {
                            const [x, y, z] = pick_position?.map((v) => Formatters.mm(v)) ?? ["-", "-", "-"];

                            return html`<tr class="feeder">
                                <td>${index + 1}</td>
                                <td class="flex">${name}</td>
                                <td align="right">${photon_address}</td>
                                <td align="right">${part ?? "-"}</td>
                                <td align="right">${nozzle ?? "-"}</td>
                                <td align="right">${Formatters.mm(feed_distance_mm)} mm</td>
                                <td align="right">${Formatters.degrees(rotation_in_tape)} °</td>
                                <td align="right">${x}, ${y}, ${z} mm</td>
                                <td align="right">
                                    <gl-button
                                        name="moveHead"
                                        title="Move camera to feeder"
                                        action
                                        icon="filter_center_focus"
                                        data-item="feeder"
                                        data-feeder-name=${name}
                                        data-view="head"></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move ${nozzle} nozzle to feeder"
                                        action
                                        variant=${nozzle == "left" ? "primary" : "accent"}
                                        icon="distance"
                                        data-item="feeder"
                                        data-feeder-name=${name}
                                        data-view="nozzle"
                                        data-nozzle-name=${nozzle}></gl-button>
                                </td>
                            </tr>`;
                        },
                    )}
                </tbody>
            </table>
        </div>`;
    }

    private _renderBoardTable({ name, rotation, position: [x, y], fiducials, placements }: Board, index: number) {
        return html`<div class="table-scroll">
            <table class="board is-full-width" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Board
                </caption>
                <tbody>
                    <tr>
                        <th scope="rowgroup" class="index">#</th>
                        <th scope="rowgroup" class="flex name">Board</th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup" class="position" align="right">Machine position</th>
                        <th scope="rowgroup" class="actions" align="right"></th>
                    </tr>
                    <tr>
                        <td>${index + 1}</td>
                        <td class="flex name">${name}</td>
                        <td></td>
                        <td></td>
                        <td></td>
                        <td></td>
                        <td align="right">
                            ${Formatters.mm(x)}, ${Formatters.mm(y)} mm, ${Formatters.degrees(rotation)} °
                        </td>
                        <td align="right"></td>
                    </tr>
                </tbody>
                <tbody>
                    <tr>
                        <th scope="rowgroup" class="index">#</th>
                        <th scope="rowgroup" class="flex name">Fiducial</th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup"></th>
                        <th scope="rowgroup" class="position" align="right">Board position</th>
                        <th scope="rowgroup" class="position" align="right">Machine Position</th>
                        <th scope="rowgroup" class="actions" align="right"></th>
                    </tr>
                    ${fiducials.map(
                        ({ board_name, name, position: [lx, ly], world_position: [wx, wy] }, index) =>
                            html`<tr>
                                <td>${index + 1}</td>
                                <td class="flex name">${name}</td>
                                <td></td>
                                <td></td>
                                <td></td>
                                <td align="right">${Formatters.mm(lx)}, ${Formatters.mm(ly)} mm</td>
                                <td align="right">${Formatters.mm(wx)}, ${Formatters.mm(wy)} mm</td>
                                <td align="right">
                                    <gl-button
                                        name="moveHead"
                                        title="Move camera to fiducial"
                                        action
                                        icon="filter_center_focus"
                                        data-item="fiducial"
                                        data-board-name=${board_name}
                                        data-fiducial-name=${name}
                                        data-view="head"></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move left nozzle to fiducial"
                                        action
                                        variant="primary"
                                        icon="distance"
                                        data-item="fiducial"
                                        data-board-name=${board_name}
                                        data-fiducial-name=${name}
                                        data-nozzle-name="left"
                                        data-view="nozzle"></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move right nozzle to fiducial"
                                        action
                                        variant="accent"
                                        icon="distance"
                                        data-item="fiducial"
                                        data-board-name=${board_name}
                                        data-fiducial-name=${name}
                                        data-nozzle-name="right"
                                        data-view="nozzle"></gl-button>
                                </td>
                            </tr>`,
                    )}
                </tbody>
                <tbody>
                    <tr>
                        <th scope="rowgroup" class="index">#</th>
                        <th scope="rowgroup" class="name flex">Placement</th>
                        <th scope="rowgroup" class="value">Value</th>
                        <th scope="rowgroup" class="part">Part</th>
                        <th scope="rowgroup" class="nozzle">Nozzle</th>
                        <th scope="rowgroup" class="position" align="right">Board position</th>
                        <th scope="rowgroup" class="position" align="right">Machine position</th>
                        <th scope="rowgroup" class="actions" align="right"></th>
                    </tr>
                    ${placements.map(
                        (
                            {
                                board_name,
                                name,
                                part,
                                value,
                                nozzle,
                                position: [lx, ly],
                                rotation: lr,
                                world_position: [wx, wy],
                                world_rotation: wr,
                            },
                            index,
                        ) =>
                            html`<tr>
                                <td>${index + 1}</td>
                                <td class="flex">${name}</td>
                                <td>${value}</td>
                                <td>${part}</td>
                                <td>${nozzle}</td>
                                <td align="right">
                                    ${Formatters.mm(lx)}, ${Formatters.mm(ly)} mm, ${Formatters.degrees(lr)} °
                                </td>
                                <td align="right">
                                    ${Formatters.mm(wx)}, ${Formatters.mm(wy)} mm, ${Formatters.degrees(wr)} °
                                </td>
                                <td align="right">
                                    <gl-button
                                        name="moveHead"
                                        title="Move camera to placement"
                                        action
                                        icon="filter_center_focus"
                                        data-item="placement"
                                        data-board-name=${board_name}
                                        data-placement-name=${name}
                                        data-view="head"></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move left nozzle to placement"
                                        action
                                        variant="primary"
                                        icon="distance"
                                        data-item="placement"
                                        data-board-name=${board_name}
                                        data-placement-name=${name}
                                        data-nozzle-name="left"
                                        data-view="nozzle"></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move right nozzle to placement"
                                        action
                                        variant="accent"
                                        icon="distance"
                                        data-item="placement"
                                        data-board-name=${board_name}
                                        data-placement-name=${name}
                                        data-nozzle-name="right"
                                        data-view="nozzle"></gl-button>
                                </td>
                            </tr>`,
                    )}
                </tbody>
            </table>
        </div> `;
    }

    private _renderCurrentItem() {
        const { _buttons: buttons, _currentItemKey: key, _currentItem: item, _currentView: view } = this;

        if (!key || !item || !view) return nothing;

        let parts: unknown[] = [];

        const topCameraPart =
            view == "head" ? html`<df-camera-preview slot="camera" show-top></df-camera-preview>` : nothing;

        const withPart = view[0] == "nozzle" ? html`with ${view[1]} nozzle` : html`with top camera`;

        const buttonsParts = [
            view == "head" ? [buttons.showWithLeftNozzle(), buttons.showWithRightNozzle()] : nothing,
            view[0] == "nozzle" && view[1] == "left" ? [buttons.showWithLeftNozzle(), buttons.showInCamera()] : nothing,
            view[0] == "nozzle" && view[1] == "right"
                ? [buttons.showWithRightNozzle(), buttons.showInCamera()]
                : nothing,
            buttons.parkAndReturn(),
        ];

        if (key == "visual_home") {
            parts = [html`<p>Showing visual homing fiducial ${withPart}</p>`, topCameraPart];
        }
        if (key == "bottom_camera") {
            parts = [
                html`<p>Showing bottom camera ${withPart}</p>`,
                html`<df-camera-preview slot="camera" show-top></df-camera-preview>`,
            ];
        }
        if (key[0] == "feeder") {
            const feeder = item as Feeder;
            parts = [html`<p>Showing feeder <code>${feeder.name}</code> ${withPart}</p>`, topCameraPart];
        }
        if (key[0] == "fiducial") {
            const fiducial = item as Fiducial;
            parts = [
                html`<p>Showing fiducial <code>${fiducial.board_name} : ${fiducial.name}</code> ${withPart}</p>`,
                topCameraPart,
            ];
        }
        if (key[0] == "placement") {
            const placement = item as Placement;
            parts = [
                html`<p>Showing placement <code>${placement.board_name} : ${placement.name}</code> ${withPart}</p>`,
                topCameraPart,
            ];
        }

        return [...parts, ...buttonsParts];
    }

    private async _showInCamera() {
        return await this._performViewAction(this._currentItemKey, "head");
    }

    private async _showWithLeftNozzle() {
        return await this._performViewAction(this._currentItemKey, ["nozzle", "left"]);
    }

    private async _showWithRightNozzle() {
        return await this._performViewAction(this._currentItemKey, ["nozzle", "right"]);
    }

    private async _handleButtonViewAction({ source: { name, dataset } }: ButtonClickEvent) {
        const itemKey = this._itemKeyFromDataset(dataset);
        const itemView = this._itemViewFromDataset(dataset);

        if (!itemKey) {
            return console.error("can't determine item key from element dataset", { name, dataset });
        }
        if (!itemView) {
            return console.error("can't determine item view from element dataset", { name, dataset, itemKey });
        }

        return await this._performViewAction(itemKey, itemView);
    }

    private _itemKeyFromDataset(dataset: DOMStringMap): ViewableItemKey | null {
        const { item, feederName, boardName, fiducialName, placementName } = dataset;
        if (!item) {
            return null;
        }
        switch (item) {
            case "visual_home":
                return "visual_home";
            case "bottom_camera":
                return "bottom_camera";
            case "feeder":
                if (!feederName) return null;
                return ["feeder", feederName];
            case "fiducial":
                if (!boardName || !fiducialName) return null;
                return ["fiducial", boardName, fiducialName];
            case "placement":
                if (!boardName || !placementName) return null;
                return ["placement", boardName, placementName];
        }
        return null;
    }

    private _itemViewFromDataset(dataset: DOMStringMap): ItemView | null {
        const { view, nozzleName } = dataset;
        switch (view) {
            case "head":
                return "head";
            case "nozzle":
                if (!nozzleName) return null;
                return ["nozzle", nozzleName];
        }
        return null;
    }

    private async _performViewAction(key: ViewableItemKey | null, view: ItemView | null) {
        if (!key) return console.error("can not perform view action on invalid key");
        if (!view) return console.error("can not preform view action without valid view", { itemKey: key });
        return await actions.viewItem(key, view);
    }
}
