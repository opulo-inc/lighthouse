/** @type {import('stylelint').Config} */

import { propertyGroups } from "stylelint-config-clean-order";

const propertiesOrder = propertyGroups.map((properties) => ({
    noEmptyLineBetween: true,
    emptyLineBefore: "threshold",
    properties,
}));

const designTokensPath = new URL("./dist/design-tokens.css", import.meta.url).pathname;

export default {
    extends: [
        // https://github.com/stylelint/stylelint-config-standard/blob/HEAD/index.js
        "stylelint-config-standard",
        "stylelint-config-clean-order",
    ],
    overrides: [
        {
            files: ["*.ts", "*.styles.ts"],
            customSyntax: "postcss-lit",
        },
    ],
    reportNeedlessDisables: true,
    plugins: ["stylelint-declaration-block-no-ignored-properties", "stylelint-value-no-unknown-custom-properties"],
    rules: {
        // Disabled because it causes annoying warning when using Lit's
        // css tagged literal, e.g.: styles = css``;
        "no-empty-source": null,
        // Most of the "empty line" rules are all disabled since they are more
        // annoying than helpful, as their configuration options are overly
        // vague and have unwanted effects, like `rule-empty-line-before` not
        // having a way to disable it for @keyframes.
        "comment-empty-line-before": null,
        "at-rule-empty-line-before": null,
        "declaration-empty-line-before": null,
        "custom-property-empty-line-before": null,
        "rule-empty-line-before": null,
        // Disabled when using Material Symbols since there's no generic family fallback that makes sense.
        "font-family-no-missing-generic-family-keyword": [true, { ignoreFontFamilies: "Material Symbols Outlined" }],
        // Ignore un-prefixed usage of "appearance" property since it now has broad support.
        "property-no-vendor-prefix": [true, { ignoreProperties: ["appearance"] }],
        // Don't yell about mixed case for font properties like family and features.
        "value-keyword-case": ["lower", { ignoreProperties: ["/--.*font.*/"] }],
        // Allow custom properties to start with _.
        "custom-property-pattern": ["^_?([a-z][a-z0-9]*)(-[a-z0-9]+)*$"],
        // Disallow properties that would be ignored by other properties.
        // See: https://www.npmjs.com/package/stylelint-declaration-block-no-ignored-properties
        "plugin/declaration-block-no-ignored-properties": true,
        // Check for unknown css variables.
        "csstools/value-no-unknown-custom-properties": [
            true,
            {
                severity: "warning",
                importFrom: [designTokensPath],
            },
        ],
        "order/properties-order": [
            propertiesOrder,
            {
                severity: "warning",
                unspecified: "bottomAlphabetical",
                emptyLineBeforeUnspecified: "threshold",
                emptyLineMinimumPropertyThreshold: 5,
            },
        ],
    },
};
