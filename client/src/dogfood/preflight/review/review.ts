/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/cameras";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html, nothing } from "@glimmer/lit";

import type {
    Board,
    CalibrationSettings,
    Check,
    Feeder,
    Fiducial,
    Job,
    Placement,
    View,
    ViewableItem,
    ViewableItemKey,
} from "./schema";
import { actions, isBusy, store } from "./store";

@element
export class PfReview extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        tableStyles,
        css`
            .table-scroll-x {
                margin-bottom: var(--spacing-5);
            }
        `,
    ];

    @watch(store.leaves.job)
    accessor _job!: Job;

    @watch(store.leaves.state)
    accessor _state!: Check["state"];

    @watch(store.leaves.current_item)
    accessor _currentItem!: ViewableItem | null;

    @watch(store.leaves.current_key)
    accessor _currentKey!: ViewableItemKey | null;

    @watch(store.leaves.current_view)
    accessor _currentView!: View | null;

    @watch(store.leaves.settings)
    accessor _settings!: CalibrationSettings;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            park: {
                action: actions.moveToPark,
            },
            parkAndReturn: {
                label: "Back to review",
                action: actions.moveToPark,
                variant: "success",
                icon: "arrow_back",
            },
            showInCamera: {
                label: "Camera",
                action: this._showInCamera,
                variant: "secondary",
                icon: "filter_center_focus",
            },
            showWithLeftNozzle: {
                label: "Left nozzle",
                action: this._showWithLeftNozzle,
                variant: "secondary",
                icon: "distance",
            },
            showWithRightNozzle: {
                label: "Right nozzle",
                action: this._showWithRightNozzle,
                variant: "secondary",
                icon: "distance",
            },
            confirm: {
                label: "Start flight",
                action: actions.confirm,
                variant: "success",
            },
        },
        {
            busy: () => this._isBusy,
        },
    );

    protected override render(): unknown {
        const { _state, _buttons: buttons } = this;

        const parts = {
            initial: () => html`<p>Initializing...</p>`,
            ready: () => this._renderReady(),
            viewing_item: () => this._renderCurrentItem(),
            done: () => html`<p>Done!</p>`,
        }[_state];

        return html` <df-step-layout label="Review"> ${buttons.cancelAndBusy()} ${parts()} </df-step-layout> `;
    }

    private _renderReady() {
        const {
            _buttons: buttons,
            _job: { boards, feeders },
            _settings,
        } = this;

        const calibrationTable = this._renderCalibrationTable(_settings);
        const feedersTable = this._renderFeedersTable(feeders);
        const boardsTable = this._renderBoardsTable(boards);

        return [
            html`<p>
                Preflight complete! Review calibration and positions and click <strong>start flight</strong> to begin
                the job.
            </p>`,
            calibrationTable,
            feedersTable,
            boardsTable,
            buttons.park(),
            buttons.confirm(),
        ];
    }

    private _renderCalibrationTable({
        workplane_z,
        nominal_homing_fiducial_position: [vx, vy],
        left_nozzle_offset: [px, py],
        right_nozzle_offset: [sx, sy],
        bottom_camera_focal_z: bz,
        bottom_camera_position: [bx, by],
        bottom_camera_pixels_per_mm: pxmm,
    }: CalibrationSettings) {
        return html`<div class="table-scroll-x">
            <table class="feeders is-full-width has-fitted-columns" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Calibration
                </caption>
                <tbody>
                    <tr>
                        <td class="grow" colspan="2">Workplane Z</td>
                        <td align="right">${Formatters.mm(workplane_z)}mm</td>
                        <td align="right"></td>
                    </tr>
                    <tr>
                        <td class="grow" colspan="2">Visual home</td>
                        <td align="right">${Formatters.mm(vx)}, ${Formatters.mm(vy)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveHead"
                                title="Move camera to visual home"
                                action
                                icon="filter_center_focus"
                                data-view-item="visual_home"
                                data-view-name="head"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle to visual home"
                                action
                                variant="primary"
                                icon="distance"
                                data-view-item="visual_home"
                                data-view-name="left"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle to visual home"
                                action
                                variant="accent"
                                icon="distance"
                                data-view-item="visual_home"
                                data-view-name="right"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="grow" colspan="2">Left nozzle</td>
                        <td align="right">${Formatters.mm(px)}, ${Formatters.mm(py)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle over bottom camera"
                                action
                                variant="primary"
                                icon="filter_center_focus"
                                data-view-item="bottom-camera"
                                data-view-name="left"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="grow" colspan="2">Right nozzle</td>
                        <td align="right">${Formatters.mm(sx)}, ${Formatters.mm(sy)}</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle over bottom camera"
                                action
                                variant="accent"
                                icon="filter_center_focus"
                                data-view-item="bottom-camera"
                                data-view-name="right"></gl-button>
                        </td>
                    </tr>
                    <tr>
                        <td class="grow">Bottom camera</td>
                        <td align="right">${Formatters.mm(pxmm, 2)} px/mm</td>
                        <td align="right">${Formatters.mm(bx)}, ${Formatters.mm(by)}, ${Formatters.mm(bz)} mm</td>
                        <td align="right">
                            <gl-button
                                name="moveNozzle"
                                title="Move left nozzle over bottom camera"
                                action
                                variant="primary"
                                icon="distance"
                                data-view-item="bottom-camera"
                                data-view-name="left"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle over bottom camera"
                                action
                                variant="accent"
                                icon="distance"
                                data-view-item="bottom-camera"
                                data-view-name="right"></gl-button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>`;
    }

    private _renderFeedersTable(feeders: Feeder[]) {
        return html`<div class="table-scroll-x">
            <table class="feeders is-full-width has-fitted-columns" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Feeders
                </caption>
                <thead>
                    <tr>
                        <th class="index">#</th>
                        <th class="grow name">Name</th>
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
                                <td class="grow">${name}</td>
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
                                        data-view-item="feeder"
                                        data-view-name="head"
                                        data-feeder-name=${name}></gl-button>
                                    <gl-button
                                        name="moveNozzle"
                                        title="Move ${nozzle} nozzle to feeder"
                                        action
                                        variant=${nozzle == "left" ? "primary" : "accent"}
                                        icon="distance"
                                        data-view-item="feeder"
                                        data-view-name=${nozzle}
                                        data-feeder-name=${name}></gl-button>
                                </td>
                            </tr>`;
                        },
                    )}
                </tbody>
            </table>
        </div>`;
    }

    private _renderBoardsTable(boards: Board[]) {
        return html`<div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns" @--button-click=${this._handleButtonViewAction}>
                <caption>
                    Boards
                </caption>
                ${boards.map((board, index) => this._renderBoardTable(board, index))}
            </table>
        </div>`;
    }

    private _renderBoardTable({ name, rotation, position: [x, y], fiducials, placements }: Board, index: number) {
        return html`
            <tbody>
                <tr>
                    <th scope="rowgroup" class="index">#</th>
                    <th scope="rowgroup" class="grow name">Board</th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup"></th>
                    <th scope="rowgroup" class="position" align="right">Machine position</th>
                    <th scope="rowgroup" class="actions" align="right"></th>
                </tr>
                <tr>
                    <td>${index + 1}</td>
                    <td class="grow name">${name}</td>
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
                    <th scope="rowgroup" class="grow name">Fiducial</th>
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
                            <td class="grow name">${name}</td>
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
                                    data-view-item="fiducial"
                                    data-view-name="head"
                                    data-board-name=${board_name}
                                    data-fiducial-name=${name}></gl-button>
                                <gl-button
                                    name="moveNozzle"
                                    title="Move left nozzle to fiducial"
                                    action
                                    variant="primary"
                                    icon="distance"
                                    data-view-item="fiducial"
                                    data-view-name="left"
                                    data-board-name=${board_name}
                                    data-fiducial-name=${name}></gl-button>
                                <gl-button
                                    name="moveNozzle"
                                    title="Move right nozzle to fiducial"
                                    action
                                    variant="accent"
                                    icon="distance"
                                    data-view-item="fiducial"
                                    data-view-name="right"
                                    data-board-name=${board_name}
                                    data-fiducial-name=${name}></gl-button>
                            </td>
                        </tr>`,
                )}
            </tbody>
            <tbody>
                <tr>
                    <th scope="rowgroup" class="index">#</th>
                    <th scope="rowgroup" class="name grow">Placement</th>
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
                            <td class="grow">${name}</td>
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
                                    data-view-item="placement"
                                    data-view-name="head"
                                    data-board-name=${board_name}
                                    data-placement-name=${name}></gl-button>
                                <gl-button
                                    name="moveNozzle"
                                    title="Move left nozzle to placement"
                                    action
                                    variant="primary"
                                    icon="distance"
                                    data-view-item="placement"
                                    data-view-name="left"
                                    data-board-name=${board_name}
                                    data-placement-name=${name}></gl-button>
                                <gl-button
                                    name="moveNozzle"
                                    title="Move right nozzle to placement"
                                    action
                                    variant="accent"
                                    icon="distance"
                                    data-view-item="placement"
                                    data-view-name="right"
                                    data-board-name=${board_name}
                                    data-placement-name=${name}></gl-button>
                            </td>
                        </tr>`,
                )}
            </tbody>
        `;
    }

    private *_renderCurrentItem() {
        const { _buttons: buttons, _currentKey, _currentItem, _currentView } = this;

        if (!_currentKey || !_currentItem || !_currentView) return nothing;

        const [viewItemType, ..._] = _currentKey;

        yield buttons.showWithLeftNozzle(_currentView !== "left");
        yield buttons.showWithRightNozzle(_currentView !== "right");
        yield buttons.showInCamera(_currentView !== "head");
        yield buttons.parkAndReturn();
        const viewNamePart = {
            head: "top camera",
            nozzle: `${_currentView} nozzle`,
            left: "left nozzle",
            right: "right nozzle",
        }[_currentView];

        switch (viewItemType) {
            case "visual_home":
                yield html`<p>Showing visual home with ${viewNamePart}</p>`;
                break;
            case "bottom_camera":
                yield html`<df-cameras slot="camera" show-bottom></df-cameras>`;
                yield html`<p>Showing bottom camera with ${viewNamePart}</p>`;
                break;
            case "feeder": {
                const feeder = _currentItem as Feeder;
                yield html`<p>Showing feeder ${feeder.name} with ${viewNamePart}</p>`;
                break;
            }
            case "fiducial": {
                const fiducial = _currentItem as Fiducial;
                yield html`<p>Showing fiducial ${fiducial.board_name} : ${fiducial.name} with ${viewNamePart}</p>`;
                break;
            }
            case "placement": {
                const placement = _currentItem as Placement;
                yield html`
                    <p>Showing placement ${placement.board_name} : ${placement.name} with ${viewNamePart}</p>
                    <p>
                        <strong>Note:</strong> the nozzle is 1mm higher than the placement to avoid touching
                        solderpaste.
                    </p>
                `;
                break;
            }
        }

        if (_currentView === "head") {
            yield html`<df-cameras slot="camera" show-top></df-cameras>`;
        }

        return;
    }

    private async _showInCamera() {
        return await this._changeCurrentView("head");
    }

    private async _showWithLeftNozzle() {
        return await this._changeCurrentView("left");
    }

    private async _showWithRightNozzle() {
        return await this._changeCurrentView("right");
    }

    private async _handleButtonViewAction({ source: { name, dataset } }: ButtonClickEvent) {
        const { viewItem, viewName, feederName, fiducialName, boardName, placementName } = dataset;

        if (!viewItem || !viewName) {
            return console.error("button is missing viewItem and viewName data attributes", { name });
        }

        let key: ViewableItemKey | null = null;

        switch (viewItem) {
            case "visual_home":
                key = ["visual_home", viewName as View];
                break;
            case "bottom-camera":
                key = ["bottom_camera", viewName as View];
                break;
            case "feeder":
                if (!feederName) {
                    return console.error("feeder button is missing feederName data attribute", { name });
                }
                key = ["feeder", feederName, viewName as View];
                break;
            case "fiducial":
                if (!boardName || !fiducialName) {
                    return console.error("fiducial button is missing boardName or fiducialName data attribute", {
                        name,
                    });
                }
                key = ["fiducial", boardName, fiducialName, viewName as View];
                break;
            case "placement":
                if (!boardName || !placementName) {
                    return console.error("placement button is missing boardName or placementName data attribute", {
                        name,
                    });
                }
                key = ["placement", boardName, placementName, viewName as View];
                break;
            default:
                return console.error("button has unknown viewItem data attribute", { name, viewItem });
        }

        return await this._viewItem(key);
    }

    private async _changeCurrentView(view: View) {
        const { _currentKey } = this;
        if (!_currentKey) return console.error("can not perform view action on invalid key");

        const newKey = [..._currentKey.slice(0, -1), view] as ViewableItemKey;

        return await this._viewItem(newKey);
    }

    private async _viewItem(key: ViewableItemKey) {
        console.log("viewing item", key);
        return await actions.viewItem(key);
    }
}
