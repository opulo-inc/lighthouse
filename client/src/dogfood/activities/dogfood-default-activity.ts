/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { ButtonClickEvent, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { classMap, element, html } from "@glimmer/lit";

import { useSelector } from "@glimmer/common/yrsa";
import { renderTable } from "@glimmer/workbenches/base";
import { dogfoodStore, type BoardConfig, type FeedersConfig, type JobConfig } from "../stores/dogfood";
import styles from "./dogfood-default-activity.styles";

@element
export class GlDogfoodDefaultActivity extends GlimmerElement {
    static override styles = [...GlimmerElement.styles, styles, tableStyles];

    private _config = useSelector(
        this,
        dogfoodStore.select(({ config }) => config),
    );

    override render() {
        const config = this._config.get();
        const jobConfig = config.job;
        const feedersConfig = config.feeders;

        const boardTables = Object.values(jobConfig.boards).map((boardConfig) => this._renderBoardTable(boardConfig));

        return html`<gl-tab-group>
            <gl-workbench-header>
                <span slot="title">Job</span>
                <gl-tabnav slot="tabs">
                    <gl-tabnav-item value="placements" selected icon="my_location">Placements</gl-tabnav-item>
                    <gl-tabnav-item value="feeders" icon="measuring_tape">Feeders</gl-tabnav-item>
                    <gl-tabnav-item value="parts" icon="memory">Parts</gl-tabnav-item>
                </gl-tabnav>
                <gl-button
                    slot="actions"
                    variant="accent"
                    icon="list_alt_check"
                    @click=${this._handleStartPreflightClick}
                    >Start Preflight</gl-button
                >
            </gl-workbench-header>
            <gl-tab-panel name="placements">
                <gl-stack grow="1" padding="3" spacing="2"> ${boardTables} </gl-stack>
            </gl-tab-panel>
            <gl-tab-panel name="feeders">
                <gl-stack grow="1" padding="3" spacing="2"> ${this._renderFeedersTable(feedersConfig)} </gl-stack>
            </gl-tab-panel>
            <gl-tab-panel name="parts">
                <gl-stack grow="1" padding="3" spacing="2"> ${this._renderPartsTable(jobConfig)} </gl-stack>
            </gl-tab-panel>
        </gl-tab-group>`;
    }

    private _handleStartPreflightClick = async () => {
        await dogfoodStore.get().startPreflight();
    };

    private _renderBoardTable(boardConfig: BoardConfig) {
        const propertiesTable = renderTable({
            headers: [
                "Board",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Rotation", align: "right" },
                { text: "Enabled", align: "right" },
            ],
            body: html`<tr
                class=${classMap({
                    board: true,
                    "status-active": boardConfig.is_enabled,
                    "status-inactive": !boardConfig.is_enabled,
                })}>
                <td>${boardConfig.name}</td>
                <td align="right">
                    <code>${boardConfig.rough_position[0].toFixed(2)}</code>
                </td>
                <td align="right">
                    <code>${boardConfig.rough_position[1].toFixed(2)}</code>
                </td>
                <td align="right">
                    <code>${boardConfig.rough_rotation}°</code>
                </td>
                <td align="right">
                    <gl-button
                        data-board-name="${boardConfig.name}"
                        name="enabled"
                        toggle
                        icon="check_box_outline_blank"
                        checked-icon="check"
                        ?checked=${boardConfig.is_enabled}></gl-button>
                </td>
            </tr> `,
            buttonClickHandler: this._handleBoardAction,
        });

        return html`
            <div slot="title">${boardConfig.name}</div>
            <gl-stack horizontal spacing="1" slot="actions">Actions</gl-stack>
            <gl-stack vertical>
                <gl-stack grow="1"> ${propertiesTable} </gl-stack>
                <gl-stack grow="1"> ${this._renderFiducialsTable(boardConfig)} </gl-stack>
                <gl-stack grow="1"> ${this._renderPlacementsTable(boardConfig)} </gl-stack>
            </gl-stack>
        `;
    }
    private _renderFiducialsTable(boardConfig: BoardConfig) {
        return renderTable({
            headers: [
                "#",
                "Ref",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Diameter", align: "right" },
                { text: "Enabled", align: "right" },
            ],
            body: Object.values(boardConfig.fiducials).map((fiducial, index) => {
                const isEnabled = fiducial.is_enabled;
                return html`<tr
                    class=${classMap({ placement: true, "status-active": isEnabled, "status-inactive": !isEnabled })}>
                    <td>${index + 1}</td>
                    <td>${fiducial.reference}</td>
                    <td align="right">
                        <code>${fiducial.position[0].toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${fiducial.position[1].toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${fiducial.diameter.toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <gl-button
                            data-board-name="${boardConfig.name}"
                            data-fiducial-name="${fiducial.reference}"
                            name="enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${isEnabled}
                            ?disabled=${!boardConfig.is_enabled}></gl-button>
                    </td>
                </tr> `;
            }),
            buttonClickHandler: this._handleBoardFiducialAction,
        });
    }

    private _renderPlacementsTable(boardConfig: BoardConfig) {
        return renderTable({
            headers: [
                "#",
                "Ref",
                "Value",
                "Package",
                "Part",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Rotation", align: "right" },
                { text: "Enabled", align: "right" },
            ],
            body: Object.values(boardConfig.placements).map((placement, index) => {
                const isEnabled = placement.is_enabled;
                return html`<tr
                    class=${classMap({ placement: true, "status-active": isEnabled, "status-inactive": !isEnabled })}>
                    <td>${index + 1}</td>
                    <td>${placement.reference}</td>
                    <td>${placement.value}</td>
                    <td class="is-clipped">${placement.package}</td>
                    <td class="ref">${placement.part}</td>
                    <td align="right">
                        <code>${placement.position[0].toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${placement.position[1].toFixed(2)}</code>
                    </td>
                    <td align="right">
                        <code>${placement.rotation}°</code>
                    </td>
                    <td align="right">
                        <gl-button
                            data-board-name="${boardConfig.name}"
                            data-placement-ref="${placement.reference}"
                            name="enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${isEnabled}
                            ?disabled=${!boardConfig.is_enabled}></gl-button>
                    </td>
                </tr> `;
            }),
            buttonClickHandler: this._handleBoardPlacementAction,
        });
    }

    private _handleBoardAction = async (e: ButtonClickEvent) => {
        const {
            source: {
                name: action,
                dataset: { boardName },
                checked,
            },
        } = e;
        if (!boardName || !action) {
            return;
        }
        await dogfoodStore.get().setBoardEnabled(boardName, checked);
    };
    private _handleBoardFiducialAction = async (e: ButtonClickEvent) => {
        const {
            source: {
                name: action,
                dataset: { fiducialName, boardName },
                checked,
            },
        } = e;
        if (!boardName || !fiducialName || !action) {
            return;
        }
        await dogfoodStore.get().setFiducialEnabled(boardName, fiducialName, checked);
    };

    private _handleBoardPlacementAction = async (e: ButtonClickEvent) => {
        const {
            source: {
                name: action,
                dataset: { placementRef, boardName },
                checked,
            },
        } = e;
        if (!boardName || !placementRef || !action) {
            return;
        }
        await dogfoodStore.get().setPlacementEnabled(boardName, placementRef, checked);
    };

    private _renderFeedersTable(feedersConfig: FeedersConfig) {
        return renderTable({
            headers: [
                "Name",
                "Address",
                "Part",
                { text: "Feed distance", align: "right" },
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Z", align: "right" },
                { text: "Enabled", align: "right" },
            ],
            body: Object.values(feedersConfig.feeders).map((feeder) => {
                const isEnabled = feeder.is_enabled;
                return html`<tr
                    class=${classMap({
                        feeder: true,
                        "status-active": isEnabled,
                        "status-inactive": !isEnabled,
                    })}>
                    <td>${feeder.name}</td>
                    <td>${feeder.photon_address}</td>
                    <td class="ref">${feeder.part_name ?? "None"}</td>
                    <td align="right">${feeder.feed_distance_mm.toFixed(2)} mm</td>
                    <td align="right">
                        ${feeder.pick_xyz ? html`<code>${feeder.pick_xyz[0].toFixed(2)}</code>` : "-"}
                    </td>
                    <td align="right">
                        ${feeder.pick_xyz ? html`<code>${feeder.pick_xyz[1].toFixed(2)}</code>` : "-"}
                    </td>
                    <td align="right">
                        ${feeder.pick_xyz ? html`<code>${feeder.pick_xyz[2].toFixed(2)}</code>` : "-"}
                    </td>
                    <td align="right">
                        <gl-button
                            data-feeder-name="${feeder.name}"
                            name="enabled"
                            toggle
                            icon="check_box_outline_blank"
                            checked-icon="check"
                            ?checked=${isEnabled}></gl-button>
                    </td>
                </tr>`;
            }),
            buttonClickHandler: this._handleFeederAction,
        });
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
        await dogfoodStore.get().setFeederEnabled(feederName, checked);
    };

    private _renderPartsTable(jobConfig: JobConfig) {
        return renderTable({
            headers: [
                "Name",
                { text: "Size", align: "right" },
                { text: "Thickness", align: "right" },
                { text: "Light sensitivity", align: "right" },
                { text: "Use visual align", align: "right" },
                { text: "Nozzle", align: "right" },
            ],
            body: Object.values(jobConfig.parts).map((part) => {
                return html`<tr class="part">
                    <td>${part.name}</td>
                    <td align="right">${part.size} mm</td>
                    <td align="right">${part.thickness} mm</td>
                    <td align="right">${part.light_sensitivity}</td>
                    <td align="right">${part.use_visual_align}</td>
                    <td align="right">${part.nozzle}</td>
                </tr>`;
            }),
            buttonClickHandler: this._handleFeederAction,
        });
    }
}
