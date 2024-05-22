/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html } from "@glimmer/base/lit";
import type { GalleryEntries } from "@glimmer/ui/gallery";
import "../layout";
import "./badge";

export default {
    default: {
        render() {
            return html`<gl-stack>
                <h3>Standard</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge>Primary</gl-badge>
                    <gl-badge variant="secondary">Secondary</gl-badge>
                    <gl-badge variant="accent">Accent</gl-badge>
                    <gl-badge variant="danger">Danger</gl-badge>
                    <gl-badge variant="success">Success</gl-badge>
                    <gl-badge variant="ghost">Ghost</gl-badge>
                </gl-stack>
                <h3>Quiet</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge quiet>Primary</gl-badge>
                    <gl-badge quiet variant="secondary">Secondary</gl-badge>
                    <gl-badge quiet variant="accent">Accent</gl-badge>
                    <gl-badge quiet variant="danger">Danger</gl-badge>
                    <gl-badge quiet variant="success">Success</gl-badge>
                    <gl-badge quiet variant="ghost">Ghost</gl-badge>
                </gl-stack>
                <h3>Pill</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge pill>Primary</gl-badge>
                    <gl-badge pill variant="secondary">Secondary</gl-badge>
                    <gl-badge pill variant="accent">Accent</gl-badge>
                    <gl-badge pill variant="danger">Danger</gl-badge>
                    <gl-badge pill variant="success">Success</gl-badge>
                    <gl-badge pill variant="ghost">Ghost</gl-badge>
                </gl-stack>
                <h3>Counter</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge pill>1</gl-badge>
                    <gl-badge pill variant="secondary">2</gl-badge>
                    <gl-badge pill variant="accent">3</gl-badge>
                    <gl-badge pill variant="danger">4</gl-badge>
                    <gl-badge pill variant="success">10</gl-badge>
                    <gl-badge pill variant="ghost">20</gl-badge>
                </gl-stack>
                <h3>Icon</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge><gl-icon>settings</gl-icon> Primary</gl-badge>
                    <gl-badge pill variant="secondary"><gl-icon>settings</gl-icon></gl-badge>
                    <gl-badge pill variant="accent">Accent <gl-icon>settings</gl-icon></gl-badge>
                    <gl-badge pill variant="danger"><gl-icon>settings</gl-icon> Danger</gl-badge>
                    <gl-badge pill variant="success">Success 🡰</gl-badge>
                    <gl-badge pill variant="ghost"><gl-icon>settings</gl-icon></gl-badge>
                </gl-stack>
                <h3>Pulse</h3>
                <gl-stack horizontal spacing="2">
                    <gl-badge pulse pill>1</gl-badge>
                    <gl-badge pulse pill variant="secondary">2</gl-badge>
                    <gl-badge pulse pill variant="accent">3</gl-badge>
                    <gl-badge pulse pill variant="danger">4</gl-badge>
                    <gl-badge pulse pill variant="success">10</gl-badge>
                    <gl-badge pulse pill variant="ghost">20</gl-badge>
                </gl-stack>
            </gl-stack>`;
        },
    },
} satisfies GalleryEntries;
