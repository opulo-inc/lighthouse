/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import type { GalleryEntries } from "@glimmer/gallery";
import { html } from "@glimmer/lit";
import { primitiveColorNames, primitiveColorShades, semanticColorNames } from "./colors";

export default {
    default: {
        render({ host }) {
            const makeColorRow = (name: string) => {
                const swatches = primitiveColorShades.map(
                    (shade) =>
                        html`<div
                            style="text-align: center; font-size: var(--gl-font-size-xs); font-family: var(--gl-font-mono);">
                            <div style="width: 48px; height: 48px; background: var(--color-${name}-${shade});"></div>
                            ${shade}
                        </div>`,
                );

                return html`<tr>
                    <td><code>--color-${name}-*</code></td>
                    <td colspan="2"><gl-stack spacing="none" horizontal>${swatches}</gl-stack></td>
                </tr>`;
            };

            return html`
                <h3>Semantic colors</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Token</th>
                            <th>Colors</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${semanticColorNames.map((name) => makeColorRow(name))}
                    </tbody>
                </table>
                <h3>All colors</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Token</th>
                            <th>Colors</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${primitiveColorNames.map((name) => makeColorRow(name))}
                    </tbody>
                </table>
            `;
        },
    },
} satisfies GalleryEntries;
