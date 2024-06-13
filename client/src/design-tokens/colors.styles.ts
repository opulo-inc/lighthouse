/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/lit";
import { primitiveColorNames, primitiveColorShades, primitiveColors, semanticColors } from "./colors";

const primitiveColorRules = [];
for (const name of primitiveColorNames) {
    for (const shade of primitiveColorShades) {
        primitiveColorRules.push(`--color-${name}-${shade}: ${primitiveColors[name][shade]};`);
    }
}

const semanticColorRules = [];
for (const [dst, src] of Object.entries(semanticColors)) {
    for (const shade of primitiveColorShades) {
        semanticColorRules.push(`--color-${dst}-${shade}: var(--color-${src}-${shade});`);
    }
}

export default css`
    :host,
    :root {
        --color-transparent: transparent;
        --color-white: #fff;
        --color-black: #000;
        --color-not-black: #222;

        /* Primitive colors */
        ${unsafeCSS(primitiveColorRules.join("\n"))};

        /* Semantic colors */
        ${unsafeCSS(semanticColorRules.join("\n"))};

        /* Global colors */
        --gl-bg: var(--color-black);
        --gl-fg: var(--color-white);
    }
`;
