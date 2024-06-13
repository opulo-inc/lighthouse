/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { html, type TemplateResult } from "@glimmer/lit";

export function renderGalleryTable(title: string, rows: TemplateResult[]) {
    return html`
        <h3>${title}</h3>
        <table>
            <thead>
                <tr>
                    <th>Token</th>
                    <th>Value</th>
                    <th>Example</th>
                </tr>
            </thead>
            <tbody>
                ${rows}
            </tbody>
        </table>
    `;
}

export function renderGalleryRow(
    computedStyle: CSSStyleDeclaration,
    property: string,
    styleProp: string,
    content: TemplateResult | string,
) {
    return html`<tr>
        <td><code>${property}</code></td>
        <td class="is-clipped"><code>${computedStyle.getPropertyValue(property)}</code></td>
        <td style="${styleProp}: var(${property})">${content}</td>
    </tr>`;
}
