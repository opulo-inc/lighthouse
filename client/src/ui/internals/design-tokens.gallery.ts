/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, type TemplateResult } from "@glimmer/base/lit";
import type { GalleryEntries } from "../elements/element-gallery";
import "../elements/layout";

export default {
    default: {
        render({ host }) {
            const computedStyle = getComputedStyle(host);

            const makeRow = (property: string, styleProp: string, content: TemplateResult | string) => {
                return html`<tr>
                    <td><code>${property}</code></td>
                    <td class="is-clipped"><code>${computedStyle.getPropertyValue(property)}</code></td>
                    <td style="${styleProp}: var(${property})">${content}</td>
                </tr>`;
            };

            const makeHeader = () => {
                return html`<thead>
                    <tr>
                        <th>Token</th>
                        <th>Value</th>
                        <th>Example</th>
                    </tr>
                </thead>`;
            };

            const lineHeightP = html`<p>
                Beyond the shadow<br />you settle for<br />there is a miracle<br />Illuminated
            </p>`;

            const spacingDiv = html`<div
                style="width: var(--size); height: var(--size); background: var(--color-purple-600);"></div>`;
            const radiusDiv = html`<div
                style="width: 64px; height: 48px; background: var(--color-purple-600); border: 1px solid transparent; border-radius: var(--radius);"></div>`;

            const makeColorRow = (name: string) => {
                const shades = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950];

                const swatches = shades.map(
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
                <h3>Typography</h3>
                <table>
                    ${makeHeader()}
                    <tbody>
                        ${makeRow("--gl-font-sans", "font-family", "Example text")}
                        ${makeRow("--gl-font-serif", "font-family", "Example text")}
                        ${makeRow("--gl-font-mono", "font-family", "Example text")}
                        <!-- size -->
                        ${makeRow("--gl-font-size-2xs", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-xs", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-s", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-m", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-l", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-2xl", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-3xl", "font-size", "Example text")}
                        ${makeRow("--gl-font-size-4xl", "font-size", "Example text")}
                        <!-- weight -->
                        ${makeRow("--gl-font-weight-light", "font-weight", "Example text")}
                        ${makeRow("--gl-font-weight-normal", "font-weight", "Example text")}
                        ${makeRow("--gl-font-weight-semibold", "font-weight", "Example text")}
                        ${makeRow("--gl-font-weight-bold", "font-weight", "Example text")}
                        <!-- line height -->
                        ${makeRow("--gl-line-height-xs", "line-height", lineHeightP)}
                        ${makeRow("--gl-line-height-s", "line-height", lineHeightP)}
                        ${makeRow("--gl-line-height-m", "line-height", lineHeightP)}
                        ${makeRow("--gl-line-height-l", "line-height", lineHeightP)}
                        ${makeRow("--gl-line-height-xl", "line-height", lineHeightP)}
                        <!-- letter spacing -->
                        ${makeRow("--gl-letter-spacing-xs", "letter-spacing", "Example text")}
                        ${makeRow("--gl-letter-spacing-s", "letter-spacing", "Example text")}
                        ${makeRow("--gl-letter-spacing-m", "letter-spacing", "Example text")}
                        ${makeRow("--gl-letter-spacing-l", "letter-spacing", "Example text")}
                        ${makeRow("--gl-letter-spacing-xl", "letter-spacing", "Example text")}
                    </tbody>
                </table>
                <h3>Spacing</h3>
                <table>
                    ${makeHeader()}
                    <tbody>
                        ${makeRow("--gl-spacing-0", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-1", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-2", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-3", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-4", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-5", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-6", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-7", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-8", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-9", "--size", spacingDiv)}
                        ${makeRow("--gl-spacing-10", "--size", spacingDiv)}
                    </tbody>
                </table>
                <h3>Border radius</h3>
                <table>
                    ${makeHeader()}
                    <tbody>
                        ${makeRow("--gl-radius-none", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-s", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-m", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-l", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-xl", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-circle", "--radius", radiusDiv)}
                        ${makeRow("--gl-radius-pill", "--radius", radiusDiv)}
                    </tbody>
                </table>
                <h3>Semantic colors</h3>
                <table>
                    <thead>
                        <tr>
                            <th>Token</th>
                            <th>Colors</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${makeColorRow("primary")} ${makeColorRow("accent")} ${makeColorRow("secondary")}
                        ${makeColorRow("negative")}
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
                        ${makeColorRow("gray")} ${makeColorRow("red")} ${makeColorRow("orange")}
                        ${makeColorRow("amber")} ${makeColorRow("yellow")} ${makeColorRow("lime")}
                        ${makeColorRow("green")} ${makeColorRow("teal")} ${makeColorRow("cyan")} ${makeColorRow("sky")}
                        ${makeColorRow("blue")} ${makeColorRow("indigo")} ${makeColorRow("violet")}
                        ${makeColorRow("purple")} ${makeColorRow("fuchsia")} ${makeColorRow("pink")}
                        ${makeColorRow("rose")}
                    </tbody>
                </table>
            `;
        },
    },
} satisfies GalleryEntries;
