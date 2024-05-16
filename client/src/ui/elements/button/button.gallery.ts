/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "../text-input";
import "./button";

export default {
    default: {
        render() {
            return html`<gl-stack spacing="m">
                <gl-columns>
                    <gl-stack spacing="m">
                        <h3>Standard</h3>
                        <gl-stack horizontal>
                            <gl-button>Normal</gl-button>
                            <gl-button variant="accent">Accent</gl-button>
                            <gl-button variant="secondary">Secondary</gl-button>
                            <gl-button variant="negative">Negative</gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button disabled>Normal</gl-button>
                            <gl-button disabled variant="accent">Accent</gl-button>
                            <gl-button disabled variant="secondary">Secondary</gl-button>
                            <gl-button disabled variant="negative">Negative</gl-button>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack spacing="m">
                        <h3>Quiet</h3>
                        <gl-stack horizontal>
                            <gl-button quiet>Normal</gl-button>
                            <gl-button quiet variant="accent">Accent</gl-button>
                            <gl-button quiet variant="secondary">Secondary</gl-button>
                            <gl-button quiet variant="negative">Negative</gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button disabled quiet>Normal</gl-button>
                            <gl-button disabled quiet variant="accent">Accent</gl-button>
                            <gl-button disabled quiet variant="secondary">Secondary</gl-button>
                            <gl-button disabled quiet variant="negative">Negative</gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
                <gl-columns>
                    <gl-stack spacing="m">
                        <h3>Icon</h3>
                        <gl-stack horizontal>
                            <gl-button icon="home">Home</gl-button>
                            <gl-button icon="home"></gl-button>
                            <gl-button variant="accent" icon="home"></gl-button>
                            <gl-button variant="secondary" icon="home"></gl-button>
                            <gl-button variant="negative" icon="home"></gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button disabled icon="home">Home</gl-button>
                            <gl-button disabled icon="home"></gl-button>
                            <gl-button disabled variant="accent" icon="home"></gl-button>
                            <gl-button disabled variant="secondary" icon="home"></gl-button>
                            <gl-button disabled variant="negative" icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack spacing="m">
                        <h3>Quiet icon</h3>
                        <gl-stack horizontal>
                            <gl-button quiet icon="home">Home</gl-button>
                            <gl-button quiet icon="home"></gl-button>
                            <gl-button quiet variant="accent" icon="home"></gl-button>
                            <gl-button quiet variant="secondary" icon="home"></gl-button>
                            <gl-button quiet variant="negative" icon="home"></gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button disabled quiet icon="home">Home</gl-button>
                            <gl-button disabled quiet icon="home"></gl-button>
                            <gl-button disabled quiet variant="accent" icon="home"></gl-button>
                            <gl-button disabled quiet variant="secondary" icon="home"></gl-button>
                            <gl-button disabled quiet variant="negative" icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
                <gl-columns>
                    <gl-stack spacing="m">
                        <h3>Loading</h3>
                        <gl-stack horizontal>
                            <gl-button loading>Normal</gl-button>
                            <gl-button loading variant="accent">Accent</gl-button>
                            <gl-button loading variant="secondary">Secondary</gl-button>
                            <gl-button loading variant="negative">Negative</gl-button>
                            <gl-button loading icon="home"></gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button disabled loading>Normal</gl-button>
                            <gl-button disabled loading variant="accent">Accent</gl-button>
                            <gl-button disabled loading variant="secondary">Secondary</gl-button>
                            <gl-button disabled loading variant="negative">Negative</gl-button>
                            <gl-button disabled loading icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack spacing="m">
                        <h3>Quiet loading</h3>
                        <gl-stack horizontal>
                            <gl-button quiet loading>Normal</gl-button>
                            <gl-button quiet loading variant="accent">Accent</gl-button>
                            <gl-button quiet loading variant="secondary">Secondary</gl-button>
                            <gl-button quiet loading variant="negative">Negative</gl-button>
                            <gl-button quiet loading icon="home"></gl-button>
                        </gl-stack>
                        <gl-stack horizontal>
                            <gl-button quiet disabled loading>Normal</gl-button>
                            <gl-button quiet disabled loading variant="accent">Accent</gl-button>
                            <gl-button quiet disabled loading variant="secondary">Secondary</gl-button>
                            <gl-button quiet disabled loading variant="negative">Negative</gl-button>
                            <gl-button quiet disabled loading icon="home"></gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
                <gl-columns>
                    <gl-stack spacing="m">
                        <h3>Grouping</h3>
                        <gl-stack>
                            <gl-button-group spacing="none">
                                <gl-button icon="skip_previous"></gl-button>
                                <gl-button icon="fast_rewind"></gl-button>
                                <gl-button icon="play_arrow"></gl-button>
                                <gl-button icon="fast_forward"></gl-button>
                                <gl-button icon="skip_next"></gl-button>
                            </gl-button-group>
                            <gl-button-group>
                                <gl-button icon="skip_previous"></gl-button>
                                <gl-button icon="fast_rewind"></gl-button>
                                <gl-button icon="play_arrow"></gl-button>
                                <gl-button icon="fast_forward"></gl-button>
                                <gl-button icon="skip_next"></gl-button>
                            </gl-button-group>
                            <gl-button-group spacing="s">
                                <gl-button icon="skip_previous"></gl-button>
                                <gl-button icon="fast_rewind"></gl-button>
                                <gl-button icon="play_arrow"></gl-button>
                                <gl-button icon="fast_forward"></gl-button>
                                <gl-button icon="skip_next"></gl-button>
                            </gl-button-group>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack spacing="m">
                        <h3>Quiet grouping</h3>
                        <gl-stack>
                            <gl-stack horizontal>
                                <gl-stack>
                                    <gl-button-group spacing="none">
                                        <gl-button quiet icon="skip_previous"></gl-button>
                                        <gl-button quiet icon="fast_rewind"></gl-button>
                                        <gl-button quiet icon="play_arrow"></gl-button>
                                        <gl-button quiet icon="fast_forward"></gl-button>
                                        <gl-button quiet icon="skip_next"></gl-button>
                                    </gl-button-group>
                                    <gl-button-group>
                                        <gl-button quiet icon="skip_previous"></gl-button>
                                        <gl-button quiet icon="fast_rewind"></gl-button>
                                        <gl-button quiet icon="play_arrow"></gl-button>
                                        <gl-button quiet icon="fast_forward"></gl-button>
                                        <gl-button quiet icon="skip_next"></gl-button>
                                    </gl-button-group>
                                    <gl-button-group spacing="s">
                                        <gl-button quiet icon="skip_previous"></gl-button>
                                        <gl-button quiet icon="fast_rewind"></gl-button>
                                        <gl-button quiet icon="play_arrow"></gl-button>
                                        <gl-button quiet icon="fast_forward"></gl-button>
                                        <gl-button quiet icon="skip_next"></gl-button>
                                    </gl-button-group>
                                </gl-stack>
                            </gl-stack>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
                <gl-columns>
                    <gl-stack spacing="m">
                        <h3>Actions & toggles</h3>
                        <gl-stack>
                            <gl-button-group>
                                <gl-button action variant="normal" icon="settings"></gl-button>
                                <gl-button action variant="accent" icon="refresh"></gl-button>
                                <gl-button action variant="secondary" icon="edit"></gl-button>
                                <gl-button action variant="negative" icon="cancel"></gl-button>
                                <gl-button action disabled icon="cancel"></gl-button>
                            </gl-button-group>
                            <gl-button-group>
                                <gl-button name="case" toggle checked icon="match_case"></gl-button>
                                <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                                <gl-button name="search" disabled toggle icon="search"></gl-button>
                            </gl-button-group>
                        </gl-stack>
                    </gl-stack>
                    <gl-stack spacing="m">
                        <h3>Full width</h3>
                        <gl-stack>
                            <gl-button full-width>Normal</gl-button>
                        </gl-stack>
                    </gl-stack>
                </gl-columns>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
