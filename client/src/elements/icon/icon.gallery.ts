/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import "./icon";

export default {
    default: {
        render() {
            return html`
                <p>Emphasis</p>
                <div style="font-size: 4rem;">
                    <gl-icon emphasis="low">home</gl-icon>
                    <gl-icon>home</gl-icon>
                    <gl-icon emphasis="high">home</gl-icon>
                </div>
                <p>Optical size</p>
                <div style="font-size: 4rem;">
                    <gl-icon optical-size="s">home</gl-icon>
                    <gl-icon optical-size="m">home</gl-icon>
                    <gl-icon optical-size="l">home</gl-icon>
                    <gl-icon optical-size="xl">home</gl-icon>
                </div>
                <p>Fill</p>
                <div style="font-size: 4rem;">
                    <gl-icon>home</gl-icon>
                    <gl-icon fill>home</gl-icon>
                </div>
                <p>Label</p>
                <div style="font-size: 4rem;">
                    <gl-icon label="home">home</gl-icon>
                </div>
            `;
        },
    },
} satisfies GalleryEntries;
