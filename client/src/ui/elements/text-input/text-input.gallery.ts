/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "../element-gallery";
import "../layout";
import "./text-input";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <gl-text-input label="Basic" value="basic input"></gl-text-input>
                <gl-text-input label="Disabled" disabled value="disabled input"></gl-text-input>
                <gl-text-input label="Readonly" readonly value="readonly input"></gl-text-input>
                <gl-text-input label="Required" required value=""></gl-text-input>
                <gl-text-input label="Invalid" pattern="abc" value="bad"></gl-text-input>

                <gl-text-input label="Add-ons" value="with add ons">
                    <gl-icon slot="prefix">home</gl-icon>
                    <gl-icon slot="suffix">home</gl-icon>
                    <span slot="label-suffix">20</span>
                </gl-text-input>

                <gl-text-input label="Quiet" quiet value="quiet input"></gl-text-input>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
