/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { watch } from "@glimmer/common/yrsa";
import Formatters from "@glimmer/dogfood/common/formatters";
import "@glimmer/dogfood/components/cameras";
import { store as feedersStore, type Feeder } from "@glimmer/dogfood/feeders/store";
import { store as jobStore, type Board } from "@glimmer/dogfood/job/store";
import { store as settingsStore, type SimplifiedSettings } from "@glimmer/dogfood/settings/store";
import { defineButtons } from "@glimmer/dogfood/wizards/components/buttons";
import { baseStepStyles } from "@glimmer/dogfood/wizards/components/step-layout";
import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html, nothing } from "@glimmer/lit";

import type { Flow, View, ViewableItem } from "./schema";
import { actions, isBusy, store } from "./store";

function statusBadge({ cls, title, text, variant }: { text: string; cls?: string; title?: string; variant?: string }) {
    return html`<gl-badge class="status ${cls}" variant=${variant ?? "primary"} pill title=${title ?? text}>
        <span>${text}</span>
    </gl-badge>`;
}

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

    @watch(store.select((flow) => flow))
    accessor _flow!: Flow;

    @watch(jobStore.leaves.boards)
    accessor _boards!: Board[];

    @watch(feedersStore.leaves.feeders)
    accessor _feeders!: Feeder[];

    @watch(settingsStore.leaves.settings)
    accessor _settings!: SimplifiedSettings;

    @watch(isBusy)
    accessor _isBusy!: boolean;

    private _buttons = defineButtons(
        {
            park: {
                action: actions.stopViewing,
            },
            parkAndReturn: {
                label: "Back to review",
                action: actions.stopViewing,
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
        const { _flow, _buttons: buttons } = this;
        const { state } = _flow;

        const parts = {
            initial: () => html`<p>Initializing...</p>`,
            ready: () => this._renderReady(),
            viewing_item: () => this._renderCurrentItem(),
            done: () => html`<p>Done!</p>`,
        }[state];

        return html` <df-step-layout label="Review"> ${buttons.cancelAndBusy()} ${parts()} </df-step-layout> `;
    }

    private _renderReady() {
        const { _buttons: buttons, _boards: boards, _feeders: feeders, _settings } = this;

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
    }: SimplifiedSettings) {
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
                                data-view-item="bottom_camera"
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
                                data-view-item="bottom_camera"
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
                                data-view-item="bottom_camera"
                                data-view-name="left"></gl-button>
                            <gl-button
                                name="moveNozzle"
                                title="Move right nozzle over bottom camera"
                                action
                                variant="accent"
                                icon="distance"
                                data-view-item="bottom_camera"
                                data-view-name="right"></gl-button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>`;
    }

    private _renderFeedersTable(feeders: Feeder[]) {
        /* TODO: This duplicates a lot of code from setup-job and preflight/feeders */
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
                    status = statusBadge({ variant: "danger", cls: "disabled", text: "disabled" });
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
        );

        return html`<div class="table-scroll-x">
            <table class="is-full-width has-fitted-columns" @--button-click=${this._handleButtonViewAction}>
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
                        <th align="right"></th>
                    </tr>
                </thead>
                <tbody>
                    ${rows}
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
        const {
            _buttons: buttons,
            _flow: { item, view },
        } = this;

        if (!item || !view) return nothing;

        yield buttons.showWithLeftNozzle(view !== "left");
        yield buttons.showWithRightNozzle(view !== "right");
        yield buttons.showInCamera(view !== "head");
        yield buttons.parkAndReturn();
        const viewName = {
            head: "top camera",
            left: "left nozzle",
            right: "right nozzle",
        }[view];

        switch (item) {
            case "visual_home":
                yield html`<p>Showing <strong>visual home</strong> with ${viewName}</p>`;
                break;
            case "bottom_camera":
                yield html`<df-cameras slot="camera" show-bottom></df-cameras>`;
                yield html`<p>Showing <strong>bottom camera</strong> with ${viewName}</p>`;
                break;
            default: {
                const [itemType, ...itemNames] = item;
                yield html`<p>
                    Showing <strong>${itemType}</strong> <code>${itemNames.join(" ")}</code> with ${viewName}
                </p>`;

                if (itemType == "placement" && view !== "head") {
                    yield html`<p>
                        <strong>Note:</strong> the nozzle is 1mm higher than the placement to avoid touching
                        solderpaste.
                    </p>`;
                }
            }
        }

        if (view === "head") {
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

        const view = viewName as View;
        let item: ViewableItem | null = null;

        switch (viewItem) {
            case "visual_home":
            case "bottom_camera":
                item = viewItem;
                break;
            case "feeder":
                if (!feederName) {
                    return console.error("feeder button is missing feederName data attribute", { name });
                }
                item = ["feeder", feederName];
                break;
            case "fiducial":
                if (!boardName || !fiducialName) {
                    return console.error("fiducial button is missing boardName or fiducialName data attribute", {
                        name,
                    });
                }
                item = ["fiducial", boardName, fiducialName];
                break;
            case "placement":
                if (!boardName || !placementName) {
                    return console.error("placement button is missing boardName or placementName data attribute", {
                        name,
                    });
                }
                item = ["placement", boardName, placementName];
                break;
            default:
                return console.error("button has unknown viewItem data attribute", { name, viewItem });
        }

        if (!item) {
            return;
        }

        return await this._viewItem(item, view);
    }

    private async _changeCurrentView(newView: View) {
        const { item, view } = this._flow;
        if (!item || !view) return console.error("can not perform view action on invalid key");

        return await this._viewItem(item, newView);
    }

    private async _viewItem(item: ViewableItem, view: View) {
        console.log("viewing item", { item, view });
        return await actions.viewItem(item, view);
    }
}
