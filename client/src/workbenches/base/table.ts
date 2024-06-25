/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { isString } from "@glimmer/common/types";
import type { ButtonClickEvent } from "@glimmer/elements";
import { html, ifDefined } from "@glimmer/lit";

/* Helpers for rendering tables within workbenches */

type HeaderOptions = {
    text: string;
    align?: "left" | "right" | "center";
};

type RenderTableOptions = {
    headers: (HeaderOptions | string)[];
    body: unknown;
    classes?: string;
    buttonClickHandler?: (e: ButtonClickEvent) => any;
};

function makeCSSClassName(value: string) {
    return value.toLowerCase().replaceAll(" ", "-");
}

export function renderTable({ headers, classes, body, buttonClickHandler }: RenderTableOptions) {
    classes ??= "is-full-width";

    const headersOptions = headers.map((h) => (isString(h) ? { text: h } : h));
    const headerItems = headersOptions.map((h) => html`<th align=${ifDefined(h.align)}>${h.text}</th>`);
    const colgroupItems = headersOptions.map((h) => html`<col class="column-${makeCSSClassName(h.text)}" />`);

    return html`<table class=${classes} @--button-click=${buttonClickHandler}>
        <colgroup>
            ${colgroupItems}
        </colgroup>
        <thead>
            <tr>
                ${headerItems}
            </tr>
        </thead>
        <tbody>
            ${body}
        </tbody>
    </table>`;
}
