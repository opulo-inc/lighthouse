/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, type TemplateResult } from "lit";
import type { Glimmer } from "../../../core/glimmer";
import "../app/connecting-to-host";

export interface GalleryEntry {
    setup?(glimmer: Glimmer): void;
    render(): TemplateResult;
}

export const galleryDefs: Record<string, Record<string, GalleryEntry>> = {
    "<gl-connecting-to-host>": {
        connecting: {
            setup(glimmer) {
                glimmer.setState({
                    connection: {
                        state: "connecting",
                    },
                });
            },
            render() {
                return html`<gl-connecting-to-host></gl-connecting-to-host>`;
            },
        },
        error: {
            setup(glimmer) {
                glimmer.setState({
                    connection: {
                        state: "closed",
                    },
                });
            },
            render() {
                return html`<gl-connecting-to-host></gl-connecting-to-host>`;
            },
        },
    },
    "<gl-icon>": {
        examples: {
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
                `;
            },
        },
    },
};
