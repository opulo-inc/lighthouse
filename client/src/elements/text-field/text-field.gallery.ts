/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../button";
import "../layout";
import "./text-field";

export default {
    default: {
        render() {
            return html`<gl-columns>
                <gl-stack>
                    <gl-text-field label="Basic" value="basic input"></gl-text-field>
                    <gl-text-field label="Horizontal" horizontal value="example"></gl-text-field>
                    <gl-text-field label="Disabled" disabled value="disabled input"></gl-text-field>
                    <gl-text-field label="Readonly" readonly value="readonly input"></gl-text-field>
                    <gl-text-field label="Required" required value=""></gl-text-field>
                    <gl-text-field label="Invalid" pattern="abc" value="bad"></gl-text-field>
                    <gl-text-field label="Icons" value="with static icons">
                        <gl-icon slot="prefix">home</gl-icon>
                        <gl-icon slot="suffix">home</gl-icon>
                        <span slot="label-suffix">20</span>
                    </gl-text-field>
                    <gl-text-field name="port" label="Actions" value="with actions">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                        <gl-button action variant="secondary" icon="edit"></gl-button>
                        <gl-button action variant="danger" icon="cancel"></gl-button>
                        <gl-button action disabled icon="cancel"></gl-button>
                    </gl-text-field>
                    <gl-text-field
                        name="port"
                        label="Actions"
                        value="with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                    </gl-text-field>
                    <gl-text-field name="port" label="Toggles" value="with toggles">
                        <gl-button name="case" toggle checked icon="match_case"></gl-button>
                        <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                        <gl-button name="search" disabled toggle icon="search"></gl-button>
                    </gl-text-field>
                    <gl-text-field name="port" label="Badges" value="with badges">
                        <gl-badge>badge</gl-badge>
                    </gl-text-field>
                    <gl-text-field name="port" label="Badges, toggles, and actions" value="with stuff">
                        <gl-badge>badge</gl-badge>
                        <gl-button name="case" toggle checked icon="match_case"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                    </gl-text-field>
                </gl-stack>
                <gl-stack>
                    <gl-text-field quiet label="Quiet basic" value="basic input"></gl-text-field>
                    <gl-text-field quiet horizontal label="Horizontal" value="example"></gl-text-field>
                    <gl-text-field quiet label="Quiet disabled" disabled value="disabled input"></gl-text-field>
                    <gl-text-field quiet label="Quiet readonly" readonly value="readonly input"></gl-text-field>
                    <gl-text-field quiet label="Quiet required" required value=""></gl-text-field>
                    <gl-text-field quiet label="Quiet invalid" pattern="abc" value="bad"></gl-text-field>
                    <gl-text-field quiet label="Quiet icons" value="with static icons">
                        <gl-icon slot="prefix">home</gl-icon>
                        <gl-icon slot="suffix">home</gl-icon>
                        <span slot="label-suffix">20</span>
                    </gl-text-field>
                    <gl-text-field quiet name="port" label="Actions" value="with actions">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                        <gl-button action variant="secondary" icon="edit"></gl-button>
                        <gl-button action variant="danger" icon="cancel"></gl-button>
                        <gl-button action disabled icon="cancel"></gl-button>
                    </gl-text-field>
                    <gl-text-field
                        quiet
                        name="port"
                        label="Actions"
                        value="with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                    </gl-text-field>
                    <gl-text-field quiet name="port" label="Toggles" value="with toggles">
                        <gl-button name="case" toggle checked icon="match_case"></gl-button>
                        <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                        <gl-button name="search" disabled toggle icon="search"></gl-button>
                    </gl-text-field>
                    <gl-text-field quiet name="port" label="Badges" value="with badges">
                        <gl-badge>badge</gl-badge>
                    </gl-text-field>
                    <gl-text-field quiet name="port" label="Badges, toggles, and actions" value="with stuff">
                        <gl-badge>badge</gl-badge>
                        <gl-button name="case" toggle checked icon="match_case"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                    </gl-text-field>
                </gl-stack>
            </gl-columns>`;
        },
    },
} satisfies GalleryEntries;
