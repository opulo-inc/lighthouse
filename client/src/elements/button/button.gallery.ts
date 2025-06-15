/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { uppercaseFirstLetter } from "@glimmer/common/string";
import type { GalleryEntries } from "@glimmer/gallery";
import { html, spreadProps } from "@glimmer/lit";
import "../text-input";
import "./button";
import type { GlButton } from "./button";

// TODO: Icons

export default {
    default: {
        render() {
            const variants: GlButton["variant"][] = ["primary", "secondary", "accent", "danger", "success", "ghost"];
            const states = {
                idle: { className: "idle" },
                hover: { className: "hover" },
                focus: { className: "focus" },
                disabled: { disabled: true },
                loading: { loading: true },
            };
            const actionStates = {
                idle: { className: "idle" },
                hover: { className: "hover" },
                focus: { className: "focus" },
                disabled: { disabled: true },
                loading: { loading: true },
                checked: { checked: true },
                "checked hover": { className: "hover", checked: true },
                "checked disabled": { disabled: true, checked: true },
            };
            const icons = ["settings", "refresh", "save", "cancel", "search", "download"];
            const iconVariants: [string, boolean][] = [
                ["primary", false],
                ["accent", true],
                ["ghost", false],
            ];

            return html` <style>
                    .grid {
                        display: grid;
                        grid-template-columns: repeat(var(--columns, 1), min-content);
                        gap: 0.5em 0.5em;
                        align-items: center;
                    }
                    .label {
                        width: 100%;
                        text-align: right;
                    }
                </style>
                <gl-stack spacing="m">
                    <h3>Standard</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant) =>
                                        html`<gl-button variant=${variant} ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Quiet</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant) =>
                                        html`<gl-button quiet variant=${variant} ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Leading icon</h3>
                    <div class="grid" style="--columns: 4">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${iconVariants.map(
                                    ([variant, quiet]) =>
                                        html`<gl-button
                                            icon="settings"
                                            variant=${variant}
                                            ?quiet=${quiet}
                                            ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Trailing icon</h3>
                    <div class="grid" style="--columns: 4">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${iconVariants.map(
                                    ([variant, quiet]) =>
                                        html`<gl-button
                                            trailing-icon="arrow_forward"
                                            variant=${variant}
                                            ?quiet=${quiet}
                                            ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Icon only</h3>
                    <div class="grid" style="--columns: 4">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${iconVariants.map(
                                    ([variant, quiet]) =>
                                        html`<gl-button
                                            icon="settings"
                                            variant=${variant}
                                            ?quiet=${quiet}
                                            ${spreadProps(props)}>
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Toggle</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(actionStates).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            variant=${variant}
                                            icon="check_box_outline_blank"
                                            checked-icon="check_box"
                                            ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Icon-only action</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(actionStates).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            action
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}
                                            ${spreadProps(props)}>
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

                    <h3>Icon-only toggle</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(actionStates).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant, index) =>
                                        html`<gl-button
                                            toggle
                                            variant=${variant}
                                            icon=${icons[index] ?? "help"}
                                            ${spreadProps(props)}>
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>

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

                    <h3>Dropdown</h3>
                    <gl-stack horizontal>
                        <gl-button dropdown></gl-button>
                        <gl-button-group split>
                            <gl-button>Dropdown</gl-button>
                            <gl-button dropdown></gl-button>
                        </gl-button-group>
                    </gl-stack>

                    <h3>Full width</h3>
                    <gl-stack>
                        <gl-button full-width>Normal</gl-button>
                    </gl-stack>

                    <h3>Thin</h3>
                    <div class="grid" style="--columns: 7">
                        ${Object.entries(states).map(
                            ([state, props]) => html`
                                <div class="label">${uppercaseFirstLetter(state)}</div>
                                ${variants.map(
                                    (variant) =>
                                        html`<gl-button thin variant=${variant} ${spreadProps(props)}>
                                            ${uppercaseFirstLetter(variant)}
                                        </gl-button>`,
                                )}
                            `,
                        )}
                    </div>
                </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
