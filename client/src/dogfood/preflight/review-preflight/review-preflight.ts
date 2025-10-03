/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { useSelector } from "@glimmer/common/yrsa";
import { GlDialog, GlimmerElement } from "@glimmer/elements";
import tableStyles from "@glimmer/elements/table/table.styles";
import { css, element, html } from "@glimmer/lit";
import { renderTable } from "@glimmer/workbenches/base";

import { Buttons } from "../components/buttons";
import "../components/camera-preview";
import { baseStepStyles } from "../components/step-layout";

import Formatters from "@glimmer/dogfood/common/formatters";
import { store, type ConfirmedBoard, type ConfirmedFeederSummary } from "./store";

@element
export class DfReviewPreflight extends GlimmerElement {
    static override styles = [
        ...GlimmerElement.styles,
        baseStepStyles,
        tableStyles,
        css`
            table {
                max-width: var(--size-container-6);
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
                ${this._renderFeedersTable(feeders)} ${this._renderBoardsAndFiducialsTable(boards)}
                ${buttons({ park: true, confirm: true })}
                <gl-dialog dismissable size="large" title="Top view">
                    <df-camera-preview show-top></df-camera-preview>
                </gl-dialog>
            </df-step-layout>
        `;
    }

    private _renderFeedersTable(feeders: Record<string, ConfirmedFeederSummary>) {
        return renderTable({
            headers: [
                "Name",
                "Part",
                "Nozzle",
                { text: "X", align: "right" },
                { text: "Y", align: "right" },
                { text: "Z", align: "right" },
                "",
            ],
            body: Object.values(feeders).map(({ name, part, nozzle, position: [x, y, z] }) => {
                return html`<tr>
                    <td>${name}</td>
                    <td>${part}</td>
                    <td>${nozzle}</td>
                    <td align="right">
                        <code>${Formatters.mm(x)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(y)}</code>
                    </td>
                    <td align="right">
                        <code>${Formatters.mm(z)}</code>
                    </td>
                    <td align="right">
                        <gl-button
                            name="moveNozzleToFeeder"
                            title="Move nozzle to feeder"
                            data-feeder-name=${name}
                            data-nozzle=${nozzle}
                            action
                            icon="distance"></gl-button>
                    </td>
                </tr>`;
            }),
            buttonClickHandler: async ({ source }) => {
                const feederName = source.dataset["feederName"];
                const nozzle = source.dataset["nozzle"];
                if (!feederName || !nozzle) {
                    return;
                }
                await store.get().moveNozzleToFeeder(nozzle, feederName);
            },
        });
    }

    private _renderBoardsAndFiducialsTable(boards: Record<string, ConfirmedBoard>) {
        return renderTable({
            headers: ["Board", "Fiducial", { text: "X", align: "right" }, { text: "Y", align: "right" }, ""],
            body: Object.values(boards).map(
                ({
                    posed: {
                        fiducials,
                        initial: { name: board_name },
                    },
                }) => {
                    return Object.values(fiducials).map(({ initial: { name: fiducial_name }, position: [x, y] }) => {
                        return html`<tr>
                            <td>${board_name}</td>
                            <td>${fiducial_name}</td>
                            <td align="right">
                                <code>${Formatters.mm(x)}</code>
                            </td>
                            <td align="right">
                                <code>${Formatters.mm(y)}</code>
                            </td>

                            <td align="right">
                                <gl-button
                                    name="moveHeadToFiducal"
                                    title="Move head to fiducial"
                                    data-board-name=${board_name}
                                    data-fiducial-name=${fiducial_name}
                                    action
                                    icon="filter_center_focus"></gl-button>
                                <gl-button
                                    name="moveNozzleToFiducial"
                                    title="Move primary nozzle to fiducial"
                                    data-board-name=${board_name}
                                    data-fiducial-name=${fiducial_name}
                                    action
                                    icon="distance"></gl-button>
                            </td>
                        </tr>`;
                    });
                },
            ),
            buttonClickHandler: async ({ source }) => {
                const action = source.name;
                const boardName = source.dataset["boardName"];
                const fiducialName = source.dataset["fiducialName"];

                if (!boardName || !fiducialName) {
                    return;
                }

                switch (action) {
                    case "moveHeadToFiducal":
                        this.shadowRoot?.querySelector<GlDialog>("gl-dialog")?.show();
                        return await store.get().moveHeadToFiducial(boardName, fiducialName);
                    case "moveNozzleToFiducial":
                        // TODO: This is currently hardcoded to the left nozzle, it should let us use either nozzle.
                        return await store.get().moveNozzleToFiducial("left", boardName, fiducialName);
                }
            },
        });
    }
}
