/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";
import type { SpacingValue } from "./spacing";

export type PaddingValue = SpacingValue;
type PaddingOne = "" | "none" | "s" | "m" | "l" | PaddingValue;
export type Padding = PaddingOne | `${PaddingOne} ${PaddingOne}`;

const nameToProperty: Record<Exclude<PaddingOne, "">, string> = {
    none: "--spacing-0",
    "0": "--spacing-0",
    "1": "--spacing-1",
    "2": "--spacing-2",
    "3": "--spacing-3",
    "4": "--spacing-4",
    "5": "--spacing-5",
    "6": "--spacing-6",
    "7": "--spacing-7",
    "8": "--spacing-8",
    "9": "--spacing-9",
    "10": "--spacing-10",
    s: "--spacing-3",
    m: "--spacing-5",
    l: "--spacing-7",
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
