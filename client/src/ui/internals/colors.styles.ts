/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css, unsafeCSS } from "@glimmer/base/lit";
import { primitiveColorNames, primitiveColorShades, primitiveColors } from "./colors";

const colorDefRules = [];
for (const name of primitiveColorNames) {
    for (const shade of primitiveColorShades) {
        colorDefRules.push(`--color-${name}-${shade}: ${primitiveColors[name][shade]};`);
    }
}

export default css`
    :host,
    :root {
        --color-transparent: transparent;
        --color-white: #fff;
        --color-black: #000;
        --color-not-black: #222;

        /* Colors */
        ${unsafeCSS(colorDefRules.join("\n"))};
    }
`;
