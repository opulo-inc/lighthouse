/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { css } from "@glimmer/lit";
import colorsStyles from "./colors.styles";

import animationStyles from "./animation.styles";
import buttonsStyles from "./buttons.styles";
import inputsStyles from "./inputs.styles";
import messageStyles from "./message.styles";
import radiusStyles from "./radius.styles";
import scrollbarStyles from "./scrollbar.styles";
import shellStyles from "./shell.styles";
import shoelaceStyles from "./shoelace.styles";
import spacingStyles from "./spacing.styles";
import typographyStyles from "./typography.styles";

// postcss-lit-disable-next-line
export default css`
    ${colorsStyles}
    ${typographyStyles}
    ${spacingStyles}
    ${animationStyles}
    ${radiusStyles}
    ${inputsStyles}
    ${buttonsStyles}
    ${shellStyles}
    ${scrollbarStyles}
    ${messageStyles}
    ${shoelaceStyles}
`;
