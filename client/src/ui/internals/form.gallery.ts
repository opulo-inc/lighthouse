/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import "../elements/button";
import type { GalleryEntries } from "../elements/element-gallery";
import "../elements/layout";
import "../elements/shoelace";
import "../elements/text-input";

export default {
    default: {
        render() {
            const _handleSubmit = (e: Event) => {
                e.preventDefault();
                const target = e.target as HTMLFormElement;
                console.log(
                    "submit",
                    target,
                    target.checkValidity(),
                    Object.fromEntries(new FormData(target).entries()),
                );
            };

            return html`<form @submit=${_handleSubmit}>
                <gl-stack style="max-width: 500px;">
                    <gl-text-input label="Example input" value="Hello"></gl-text-input>
                    <gl-text-input name="required" label="Required input" required>
                        <span slot="label-suffix">suffix</span>
                    </gl-text-input>
                    <gl-text-input horizontal label="Horizontal input" value="Hello"></gl-text-input>
                    <gl-text-input label="Example input" value="With icons!">
                        <gl-icon slot="suffix" fill>electric_bolt</gl-icon>
                    </gl-text-input>
                    <gl-text-input label="Example input" value="With icons!">
                        <gl-icon slot="prefix" fill>electric_bolt</gl-icon>
                    </gl-text-input>
                    <gl-button-group>
                        <gl-text-input name="port" label="Input with button" value="/dev/tty1"> </gl-text-input>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-button-group>
                    <gl-button-group spacing="none">
                        <gl-text-input name="port" label="Input with gapless button" value="/dev/tty1"></gl-text-input>
                        <gl-button name="connect" type="submit">Connect</gl-button>
                    </gl-button-group>
                    <gl-text-input name="port" label="Input with actions" value="/dev/tty1">
                        <gl-button action variant="primary" icon="settings"></gl-button>
                        <gl-button action variant="accent" icon="refresh"></gl-button>
                        <gl-button action variant="secondary" icon="edit"></gl-button>
                        <gl-button action variant="danger" icon="cancel"></gl-button>
                        <gl-button action disabled icon="cancel"></gl-button>
                    </gl-text-input>
                    <gl-text-input name="port" label="Input with toggles" value="/dev/tty1">
                        <gl-button name="case" toggle checked icon="match_case"></gl-button>
                        <gl-button name="regex" toggle icon="regular_expression"></gl-button>
                        <gl-button name="search" disabled toggle icon="search"></gl-button>
                    </gl-text-input>
                    <sl-switch>Example switch</sl-switch>
                    <sl-switch checked>Example switch</sl-switch>
                    <gl-stack horizontal>
                        <gl-button icon="refresh" variant="accent"></gl-button>
                        <gl-button type="reset" variant="secondary">Reset</gl-button>
                        <gl-button type="submit">Submit</gl-button>
                    </gl-stack>
                </gl-stack>
            </form>`;
        },
    },
} satisfies GalleryEntries;
