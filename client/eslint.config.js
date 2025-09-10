import eslint from "@eslint/js";
import tseslint from "typescript-eslint";
import configPrettier from "eslint-config-prettier";
import litPlugin from "eslint-plugin-lit";
import mochaPlugin from "eslint-plugin-mocha";
import wcPlugin from "eslint-plugin-wc";

export default tseslint.config(
    {
        files: ["src/**/*.ts"],
        extends: [eslint.configs.recommended, ...tseslint.configs.recommendedTypeChecked],
        languageOptions: {
            parserOptions: {
                projectService: true,
                tsconfigRootDir: import.meta.dirname,
            },
        },
        plugins: {
            lit: litPlugin,
            wc: wcPlugin,
        },
        rules: {
            ...configPrettier.rules,
            ...litPlugin.configs.recommended.rules,
            ...wcPlugin.configs.recommended.rules,
            ...wcPlugin.configs["best-practice"].rules,
            "prefer-const": ["error", { destructuring: "all" }],
            "wc/guard-super-call": "off",
            // Broken on current eslint
            "wc/no-child-traversal-in-connectedcallback": "off",
            "@typescript-eslint/no-explicit-any": "off",
            "@typescript-eslint/no-empty-function": "off",
            "@typescript-eslint/no-non-null-assertion": "warn",
            "@typescript-eslint/no-inferrable-types": ["warn", { ignoreProperties: true, ignoreParameters: true }],
            "@typescript-eslint/no-unused-vars": [
                "error",
                {
                    vars: "all",
                    args: "none",
                    ignoreRestSiblings: true,
                    varsIgnorePattern: "([Ii]gnored)|([Uu]nused)|(_)",
                },
            ],
            // See https://github.com/43081j/eslint-plugin-lit/issues/188
            "@typescript-eslint/unbound-method": "off",
            // See https://github.com/runem/lit-analyzer/issues/253
            "no-nullable-attribute-binding": "off",
        },
        settings: {
            wc: {
                elementBaseClasses: ["LitElement", "GlimmerElement"],
            },
        },
    },
    {
        /* Overrides for test files */
        files: ["src/**/*.test.ts"],
        plugins: {
            mocha: mochaPlugin,
        },
        rules: {
            ...mochaPlugin.configs.recommended.rules,
            "mocha/max-top-level-suites": "off",
            "@typescript-eslint/no-non-null-assertion": "off",
        },
    },
    {
        /* Overrides for gallery files */
        files: ["src/**/*.gallery.ts"],
        rules: {
            "@typescript-eslint/no-non-null-assertion": "off",
        },
    },
    {
        files: ["**/*.js"],
        extends: [tseslint.configs.disableTypeChecked],
    },
);
