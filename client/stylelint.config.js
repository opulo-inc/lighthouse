/** @type {import('stylelint').Config} */

export default {
    extends: ["stylelint-config-standard", "stylelint-config-recess-order"],
    overrides: [
        {
            files: ["*.ts", "*.styles.ts"],
            customSyntax: "postcss-lit",
        },
    ],
    rules: {
        "no-empty-source": null,
        "declaration-empty-line-before": null,
        "custom-property-empty-line-before": null,
        "rule-empty-line-before": null,
        "comment-empty-line-before": null,
        "font-family-no-missing-generic-family-keyword": [true, { ignoreFontFamilies: "Material Symbols Outlined" }],
        "property-no-vendor-prefix": [true, { ignoreProperties: ["appearance"] }],
        "value-keyword-case": ["lower", { ignoreProperties: ["/--.*font.*/"] }],
        "custom-property-pattern": ["^_?([a-z][a-z0-9]*)(-[a-z0-9]+)*$"],
    },
};
