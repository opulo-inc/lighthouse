/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { fillerTextLong } from "@glimmer/common/testing/filler";
import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../field";
import "../text-input";
import { confirm } from "./confirm";
import "./dialog";
import { type DialogSubmitEvent } from "./dialog.events";
import { prompt } from "./prompt";

export default {
    default: {
        render({ host }) {
            return html`
                <gl-stack spacing="3">
                    <h3>Confirm</h3>
                    <gl-button @click=${async () => console.log("confirm result", await confirm("Are you sure?"))}
                        >Basic</gl-button
                    >
                    <gl-button
                        @click=${async () =>
                            console.log(
                                "confirm result",
                                await confirm("Are you really, really sure?", {
                                    label: "Whoa, buddy",
                                    confirmText: "Yeet!",
                                    confirmVariant: "danger",
                                    cancelText: "Nuh-uh",
                                    icon: "warning",
                                }),
                            )}>
                        With customizations
                    </gl-button>
                    <gl-button
                        @click=${async () =>
                            console.log(
                                "confirm result",
                                await confirm("This one can be dismissed", {
                                    dismissable: true,
                                }),
                            )}>
                        Dismissable
                    </gl-button>

                    <h3>Prompt</h3>
                    <gl-button
                        @click=${async () =>
                            console.log(
                                "prompt result",
                                await prompt(html`
                                    <gl-field label="Say something">
                                        <gl-text-input
                                            name="something"
                                            placeholder="Type something here"
                                            required></gl-text-input>
                                    </gl-field>
                                    <gl-field label="Optional">
                                        <gl-text-input name="optional"></gl-text-input>
                                    </gl-field>
                                `),
                            )}>
                        Basic
                    </gl-button>

                    <h3>Behavior</h3>
                    <gl-button invoke-action="open" invoke-target="non-dismissable">Non-dismissable</gl-button>
                    <gl-dialog id="non-dismissable" label="Non-dismissable dialog" size="small">
                        <div>This dialog can not be dismissed, it must be explicitly closed or submitted</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary" invoke-action="dismiss" invoke-target="non-dismissable">
                                Dismiss
                            </gl-button>
                            <gl-button variant="accent" invoke-action="close" invoke-target="non-dismissable">
                                Close
                            </gl-button>
                            <gl-button variant="primary" invoke-action="submit" invoke-target="non-dismissable">
                                Submit
                            </gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="submitable">Submitable</gl-button>
                    <gl-dialog
                        id="submitable"
                        label="Submitable dialog"
                        size="small"
                        @--dialog-submit=${(e: DialogSubmitEvent) => console.log(e.value)}>
                        <div>Click a button and check the console to see which was pressed</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button
                                variant="primary"
                                value="button-1"
                                invoke-action="submit"
                                invoke-target="submitable">
                                1
                            </gl-button>
                            <gl-button
                                variant="primary"
                                value="button-2"
                                invoke-action="submit"
                                invoke-target="submitable">
                                2
                            </gl-button>
                            <gl-button
                                variant="primary"
                                value="button-3"
                                invoke-action="submit"
                                invoke-target="submitable">
                                3
                            </gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <h3>Sizes</h3>
                    <gl-button invoke-action="open" invoke-target="small">Small</gl-button>
                    <gl-dialog id="small" label="Small dialog" size="small" icon="warning" dismissable>
                        <div>Are you sure?</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary" invoke-action="dismiss" invoke-target="small">
                                Cancel
                            </gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="medium">Medium</gl-button>
                    <gl-dialog id="medium" label="Medium dialog" size="medium" dismissable>
                        <div>${fillerTextLong}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="large">Large</gl-button>
                    <gl-dialog id="large" label="Large dialog" size="large" dismissable>
                        <div>${fillerTextLong.repeat(3)}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="right">Right</gl-button>
                    <gl-dialog id="right" label="Right dialog" placement="right" dismissable>
                        <div>${fillerTextLong}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="left">Left</gl-button>
                    <gl-dialog id="left" label="Left dialog" placement="left" dismissable>
                        <div>${fillerTextLong}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>
                </gl-stack>
            `;
        },
    },
} satisfies GalleryEntries;
