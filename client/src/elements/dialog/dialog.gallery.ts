/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { confirm } from "./confirm";
import "./dialog";
import { type DialogSubmitEvent } from "./dialog.events";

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
                                    title: "Whoa, buddy",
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

                    <h3>Behavior</h3>
                    <gl-button invoke-action="open" invoke-target="non-dismissable">Non-dismissable</gl-button>
                    <gl-dialog id="non-dismissable" title="Non-dismissable dialog" size="small">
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
                        title="Submitable dialog"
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
                    <gl-dialog id="small" title="Small dialog" size="small" icon="warning" dismissable>
                        <div>Are you sure?</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary" invoke-action="dismiss" invoke-target="small">
                                Cancel
                            </gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="medium">Medium</gl-button>
                    <gl-dialog id="medium" title="Medium dialog" size="medium" dismissable>
                        <div>${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="large">Large</gl-button>
                    <gl-dialog id="large" title="Large dialog" size="large" dismissable>
                        <div>${fillerText} ${fillerText} ${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="right">Right</gl-button>
                    <gl-dialog id="right" title="Right dialog" placement="right" dismissable>
                        <div>${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button invoke-action="open" invoke-target="left">Left</gl-button>
                    <gl-dialog id="left" title="Left dialog" placement="left" dismissable>
                        <div>${fillerText}</div>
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

const fillerText =
    "You are a worm through time. The thunder song distorts you. Happiness comes. White pearls, but yellow and red in the eye. Through a mirror, inverted is made right. Leave your insides by the door. Push the fingers through the surface into the wet. You've always been the new you. You want this to be true. We stand around you while you dream. You can almost hear our words but you forget. This happens more and more now. You gave us the permission in your regulations. We wait in the stains. The word that describes this is redacted. Repeat the word. The name of the sound. It resonates in your house. After the song, time for applause. We build you till nothing remains. The egg cracks and the truth will emerge out of you. You are home. You remind us of home. You've taken your boss with your boss with you. All hair must be eaten. Under the conceptual reality behind this reality you must want these waves to drag you away. After the song, time for applause. This cliché is death out of time, breaking the first the second the third the fourth wall, the fifth wall, floor; no floor: you fall!";
