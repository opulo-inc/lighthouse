/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./dialog";
import { GlDialog } from "./dialog";

export default {
    default: {
        render({ host }) {
            const openDialog = (id: string) => {
                host.renderRoot.querySelector<GlDialog>(`#${id}`)?.show();
            };

            return html`
                <gl-stack spacing="3">
                    <gl-button invoke-action="open" invoke-target="small">Small</gl-button>
                    <gl-dialog id="small" title="Small dialog" size="small" icon="warning" dismissable>
                        <div>Are you sure?</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>
                    <gl-button @click=${() => openDialog("medium")}>Medium</gl-button>
                    <gl-dialog id="medium" title="Medium dialog" size="medium" dismissable>
                        <div>${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>
                    <gl-button @click=${() => openDialog("large")}>Large</gl-button>
                    <gl-dialog id="large" title="Large dialog" size="large" dismissable>
                        <div>${fillerText} ${fillerText} ${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button @click=${() => openDialog("right")}>Right</gl-button>
                    <gl-dialog id="right" title="Right dialog" placement="right" dismissable>
                        <div>${fillerText}</div>
                        <gl-button-group slot="footer" align="right">
                            <gl-button variant="secondary">Cancel</gl-button>
                            <gl-button variant="primary">Confirm</gl-button>
                        </gl-button-group>
                    </gl-dialog>

                    <gl-button @click=${() => openDialog("left")}>Left</gl-button>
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
