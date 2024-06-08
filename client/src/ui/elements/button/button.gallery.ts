/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import { uppercaseFirstLetter } from "@glimmer/base/string";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "../text-field";
import "./button";
import type { GlButton } from "./button";

// TODO: Icons

export default {
    default: {
        render() {
            const variants: GlButton["variant"][] = ["primary", "secondary", "accent", "danger", "success", "ghost"];
            const icons = ["settings", "refresh", "save", "cancel", "search", "download"];

            return html` <style>
                    .grid {
                        display: grid;
                        grid-template-columns: repeat(var(--columns, 1), min-content);
                        gap: 0.5em 0.5em;
                    }
                    .label {
                        width: 100%;
                        text-align: right;
                    }
                </style>
                <gl-stack spacing="m">
                    <h3>Standard</h3>
                    <div class="grid" style="--columns: 7">
                        <div class="label">Idle</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant}>${uppercaseFirstLetter(variant)}</gl-button>`,
                        )}
                        <div class="label">Hover</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant} class="hover"
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Focus</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant} class="focus"
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant} disabled
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Loading</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant} loading
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button variant=${variant} loading disabled
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                    </div>
                    <h3>Quiet</h3>
                    <div class="grid" style="--columns: 7">
                        <div class="label">Idle</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant}>${uppercaseFirstLetter(variant)}</gl-button>`,
                        )}
                        <div class="label">Hover</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant} class="hover"
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Focus</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant} class="focus"
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant} disabled
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Loading</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant} loading
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html`<gl-button quiet variant=${variant} loading disabled
                                    >${uppercaseFirstLetter(variant)}</gl-button
                                >`,
                        )}
                    </div>
                    <h3>Icons</h3>
                    <div class="grid" style="--columns: 13">
                        <div class="label">Idle</div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button icon="settings" variant=${variant}></gl-button>
                                    <gl-button icon="settings" variant=${variant}>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label"></div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button trailing-icon="arrow_forward" variant=${variant}></gl-button>
                                    <gl-button trailing-icon="arrow_forward" variant=${variant}>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label">Hover</div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button icon="settings" variant=${variant} class="hover"></gl-button>
                                    <gl-button icon="settings" variant=${variant} class="hover">
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label"></div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button trailing-icon="settings" variant=${variant} class="hover"></gl-button>
                                    <gl-button trailing-icon="settings" variant=${variant} class="hover">
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button icon="settings" variant=${variant} disabled></gl-button>
                                    <gl-button icon="settings" variant=${variant} disabled>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label"></div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button trailing-icon="arrow_forward" variant=${variant} disabled></gl-button>
                                    <gl-button trailing-icon="arrow_forward" variant=${variant} disabled>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label">Loading</div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button icon="settings" variant=${variant} loading></gl-button>
                                    <gl-button icon="settings" variant=${variant} loading>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                        <div class="label">Disabled</div>
                        ${variants.map(
                            (variant) =>
                                html` <gl-button icon="settings" variant=${variant} loading disabled></gl-button>
                                    <gl-button icon="settings" variant=${variant} loading disabled>
                                        ${uppercaseFirstLetter(variant)}
                                    </gl-button>`,
                        )}
                    </div>
                    <gl-columns>
                        <gl-stack>
                            <h3>Action</h3>
                            <div class="grid" style="--columns: 7">
                                <div class="label">Idle</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Hover</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            class="hover"
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Focus</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            class="focus"
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Checked</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            checked
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Hover</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            checked
                                            class="hover"
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Disabled</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            disabled
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Loading</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            loading
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Disabled</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            loading
                                            disabled
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                            </div>
                        </gl-stack>
                        <gl-stack>
                            <h3>Toggle</h3>
                            <div class="grid" style="--columns: 7">
                                <div class="label">Idle</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Hover</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            class="hover"
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Focus</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            class="focus"
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Checked</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            checked
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Hover</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            checked
                                            variant=${variant}
                                            class="hover"
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Disabled</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            disabled
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Loading</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            loading
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                                <div class="label">Disabled</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            loading
                                            disabled
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}></gl-button>`,
                                )}
                            </div>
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
                                <gl-button-group spacing="none">
                                    <gl-button quiet icon="skip_previous"></gl-button>
                                    <gl-button quiet icon="fast_rewind"></gl-button>
                                    <gl-button quiet icon="play_arrow"></gl-button>
                                    <gl-button quiet icon="fast_forward"></gl-button>
                                    <gl-button quiet icon="skip_next"></gl-button>
                                </gl-button-group>
                                <gl-button-group>
                                    <gl-button icon="skip_previous"></gl-button>
                                    <gl-button icon="fast_rewind"></gl-button>
                                    <gl-button icon="play_arrow"></gl-button>
                                    <gl-button icon="fast_forward"></gl-button>
                                    <gl-button icon="skip_next"></gl-button>
                                </gl-button-group>
                                <gl-button-group>
                                    <gl-button quiet icon="skip_previous"></gl-button>
                                    <gl-button quiet icon="fast_rewind"></gl-button>
                                    <gl-button quiet icon="play_arrow"></gl-button>
                                    <gl-button quiet icon="fast_forward"></gl-button>
                                    <gl-button quiet icon="skip_next"></gl-button>
                                </gl-button-group>
                            </gl-stack>
                        </gl-stack>
                        <gl-stack>
                            <h3>Dropdown</h3>
                            <gl-stack horizontal>
                                <gl-button dropdown></gl-button>
                                <gl-button-group split>
                                    <gl-button>Dropdown</gl-button>
                                    <gl-button dropdown></gl-button>
                                </gl-button-group>
                            </gl-stack>
                        </gl-stack>
                        <gl-stack>
                            <h3>Full width</h3>
                            <gl-stack>
                                <gl-button full-width>Normal</gl-button>
                            </gl-stack>
                            <h3>Thin</h3>
                            <gl-stack>
                                <gl-button thin>Normal</gl-button>
                            </gl-stack>
                        </gl-stack>
                    </gl-columns>
                </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
