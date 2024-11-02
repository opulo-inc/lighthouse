/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, fixture, html } from "@open-wc/testing";

import { GlField } from "./field";

suite("field", function () {
    test("basics", async function () {
        const el = await fixture<GlField>(html`<gl-field></gl-field>`);
        assert.instanceOf(el, GlField);
        assert.isUndefined(el.label);
        assert.isUndefined(el.required);
        assert.isUndefined(el.caption);
        assert.isUndefined(el.validationMessage);
        assert.isFalse(el.horizontal);
    });

    test("attributes", async function () {
        const el = await fixture<GlField>(
            html`<gl-field
                label="Label"
                required
                caption="Caption"
                validation-message="Validation"
                horizontal></gl-field>`,
        );
        assert.instanceOf(el, GlField);
        assert.equal(el.label, "Label");
        assert.isTrue(el.required);
        assert.equal(el.caption, "Caption");
        assert.equal(el.validationMessage, "Validation");
        assert.isTrue(el.horizontal);

        assert.isTrue(el.shadowRoot?.textContent?.includes("Label"));
        assert.isTrue(el.shadowRoot?.textContent?.includes("Caption"));
        assert.isTrue(el.shadowRoot?.textContent?.includes("Validation"));
    });

    test("auto required", async function () {
        const notRequiredEl = await fixture<GlField>(html`<gl-field><input name="input" /></gl-field>`);
        assert.isFalse(notRequiredEl.required);

        const requiredEl = await fixture<GlField>(html`<gl-field><input name="input" required /></gl-field>`);
        assert.isTrue(requiredEl.required);

        const mixedEl = await fixture<GlField>(
            html`<gl-field><input name="input" /><input name="input" required /></gl-field>`,
        );
        assert.isTrue(mixedEl.required);
    });

    test("validation", async function () {
        const el = await fixture<GlField>(html`<gl-field><input name="input" required /></gl-field>`);
        const input = el.querySelector("input")!;
        assert.isUndefined(el.validationMessage);

        input.reportValidity();
        await el.updateComplete;
        assert.isString(el.validationMessage);
        assert.isTrue(el.shadowRoot?.textContent?.includes(el.validationMessage!));

        // Clear the validation error, re-check.
        input.value = "123";
        input.reportValidity();
        input.dispatchEvent(new Event("change", { bubbles: true }));
        await el.updateComplete;
        assert.equal(el.validationMessage, "");
    });

    test("label association", async function () {
        const el = await fixture<GlField>(html`<gl-field label="Label"><input name="input" /></gl-field>`);
        const input = el.querySelector("input")!;
        assert.equal(input.ariaLabel, el.label);
    });
});
