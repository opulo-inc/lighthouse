/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/base/lit";
import type { SpacingValue } from "./spacing";

export type PaddingValue = SpacingValue;
type PaddingOne = "" | "none" | "s" | "m" | "l" | PaddingValue;
export type Padding = PaddingOne | `${PaddingOne} ${PaddingOne}`;

const nameToProperty: Record<Exclude<PaddingOne, "">, string> = {
    none: "--gl-spacing-0",
    "0": "--gl-spacing-0",
    "1": "--gl-spacing-1",
    "2": "--gl-spacing-2",
    "3": "--gl-spacing-3",
    "4": "--gl-spacing-4",
    "5": "--gl-spacing-5",
    "6": "--gl-spacing-6",
    "7": "--gl-spacing-7",
    "8": "--gl-spacing-8",
    "9": "--gl-spacing-9",
    "10": "--gl-spacing-10",
    s: "--gl-spacing-3",
    m: "--gl-spacing-5",
    l: "--gl-spacing-7",
};

const rules = Object.entries(nameToProperty)
    .map(([k, v]) => {
        const inline = `
        :host([padding^="${k} "]) {
            --padding-inline: var(${v});
        }`;
        const block = `
        :host([padding$=" ${k}"]) {
            --padding-block: var(${v});
        }`;
        const combined = `
        :host([padding="${k}"]) {
            --padding-inline: var(${v});
            --padding-block: var(${v});
        }`;
        return `${inline} ${block} ${combined}`;
    })
    .join("\n");

export const paddingStyles = css`
    ${unsafeCSS(rules)}
`;
