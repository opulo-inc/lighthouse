/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "../button";
import "../field";
import "../layout";
import "./text-input";

export default {
    default: {
        render() {
            return html`<gl-columns>
                <gl-stack>
                    <gl-field label="Basic">
                        <gl-text-input value="basic input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Horizontal" horizontal>
                        <gl-text-input value="example"></gl-text-input>
                    </gl-field>
                    <gl-field label="Disabled">
                        <gl-text-input disabled value="disabled input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Readonly">
                        <gl-text-input readonly value="readonly input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Required">
                        <gl-text-input required value=""></gl-text-input>
                    </gl-field>
                    <gl-field label="Invalid">
                        <gl-text-input pattern="abc" value="bad"></gl-text-input>
                    </gl-field>
                    <gl-field label="Icons">
                        <gl-text-input value="with static icons">
                            <gl-icon slot="prefix">home</gl-icon>
                            <gl-icon slot="suffix">home</gl-icon>
                            <span slot="label-suffix">20</span>
                        </gl-text-input>
                    </gl-field>
                    <gl-text-input name="port" label="Actions" value="with actions">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                        <gl-button action variant="secondary" icon="edit"></gl-button>
                        <gl-button action variant="danger" icon="cancel"></gl-button>
                        <gl-button action disabled icon="cancel"></gl-button>
                    </gl-text-input>
                    <gl-field label="Actions">
                        <gl-text-input
                            name="port"
                            value="with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear">
                            <gl-button action variant="primary" icon="settings"></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Toggles">
                        <gl-text-input name="port" value="with toggles">
                            <gl-button name="case" toggle checked icon="match_case"></gl-button>
                            <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                            <gl-button name="search" disabled toggle icon="search"></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Badges">
                        <gl-text-input name="port" value="with badges">
                            <gl-badge>badge</gl-badge>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Badges, toggles, and actions">
                        <gl-text-input name="port" value="with stuff">
                            <gl-badge>badge</gl-badge>
                            <gl-button name="case" toggle checked icon="match_case"></gl-button>
                            <gl-button action variant="accent" icon="refresh"></gl-button>
                        </gl-text-input>
                    </gl-field>
                </gl-stack>
                <gl-stack>
                    <gl-field label="Quiet basic">
                        <gl-text-input quiet value="basic input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Horizontal" horizontal>
                        <gl-text-input quiet value="example"></gl-text-input>
                    </gl-field>
                    <gl-field label="Quiet disabled">
                        <gl-text-input quiet disabled value="disabled input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Quiet readonly">
                        <gl-text-input quiet readonly value="readonly input"></gl-text-input>
                    </gl-field>
                    <gl-field label="Quiet required">
                        <gl-text-input quiet required value=""></gl-text-input>
                    </gl-field>
                    <gl-field label="Quiet invalid">
                        <gl-text-input quiet pattern="abc" value="bad"></gl-text-input>
                    </gl-field>
                    <gl-field label="Quiet icons">
                        <gl-text-input quiet value="with static icons">
                            <gl-icon slot="prefix">home</gl-icon>
                            <gl-icon slot="suffix">home</gl-icon>
                            <span slot="label-suffix">20</span>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Actions">
                        <gl-text-input quiet name="port" value="with actions">
                            <gl-button action variant="primary" icon="settings"></gl-button>
                            <gl-button action variant="accent" icon="refresh"></gl-button>
                            <gl-button action variant="secondary" icon="edit"></gl-button>
                            <gl-button action variant="danger" icon="cancel"></gl-button>
                            <gl-button action disabled icon="cancel"></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Actions">
                        <gl-text-input
                            quiet
                            name="port"
                            value="with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear, with actions and very long text, which causes ellipsis to appear">
                            <gl-button action variant="primary" icon="settings"></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Toggles">
                        <gl-text-input quiet name="port" value="with toggles">
                            <gl-button name="case" toggle checked icon="match_case"></gl-button>
                            <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                            <gl-button name="search" disabled toggle icon="search"></gl-button>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Badges">
                        <gl-text-input quiet name="port" label="Badges" value="with badges">
                            <gl-badge>badge</gl-badge>
                        </gl-text-input>
                    </gl-field>
                    <gl-field label="Badges, toggles, and actions">
                        <gl-text-input quiet name="port" value="with stuff">
                            <gl-badge>badge</gl-badge>
                            <gl-button name="case" toggle checked icon="match_case"></gl-button>
                            <gl-button action variant="accent" icon="refresh"></gl-button>
                        </gl-text-input>
                    </gl-field>
                </gl-stack>
            </gl-columns>`;
        },
    },
} satisfies GalleryEntries;
