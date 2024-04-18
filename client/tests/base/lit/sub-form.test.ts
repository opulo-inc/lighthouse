/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { customElement, query } from "lit/decorators.js";
import { LitElement } from "lit";
import { html, fixture } from "@open-wc/testing";
import { HasSubForm, subForm, subform } from "../../../src/base/lit/sub-form";

@customElement("test-sub-form")
class TestSubForm extends HasSubForm(LitElement) {
    @query("[name=field1]")
    field1!: HTMLInputElement;

    @query("[name=field2]")
    field2!: HTMLInputElement;

    override render() {
        return html`<form ${subform()}>
            <input type="text" name="field1" value="meep" />
            <input type="number" name="field2" />
        </form>`;
    }
}

async function setupElements() {
    const el = await fixture<TestSubForm>(html`<test-sub-form></test-sub-form>`);
    const form = await fixture<HTMLFormElement>(html`<form>${el}</form>`);
    return { form, el };
}

suite("base.lit.sub-form", function () {
    test("initial values", async function () {
        const { form } = await setupElements();

        const data = new FormData(form);
        assert.strictEqual(data.get("field1"), "meep");
        assert.strictEqual(data.get("field2"), "");
    });
    test("changing values", async function () {
        const { form, el } = await setupElements();

        el.field2.value = "123";
        el.field2.dispatchEvent(new Event("change", { bubbles: true }));

        const data = new FormData(form);
        assert.strictEqual(data.get("field1"), "meep");
        assert.strictEqual(data.get("field2"), "123");
    });
    test("submitting", async function () {
        const { form, el } = await setupElements();

        el.field2.value = "123";
        el[subForm]!.dispatchEvent(new SubmitEvent("submit"));

        const data = new FormData(form);
        assert.strictEqual(data.get("field1"), "meep");
        assert.strictEqual(data.get("field2"), "123");
    });
    test("invalid value", async function () {
        const { form, el } = await setupElements();

        el.field2.value = "invalid";
        el[subForm]!.dispatchEvent(new SubmitEvent("submit"));

        const data = new FormData(form);
        assert.strictEqual(data.get("field1"), "meep");
        assert.strictEqual(data.get("field2"), "", "should leave field empty when invalid");
    });
    test(".name", async function () {
        const { form, el } = await setupElements();
        el.name = "subform";

        const data = new FormData(form);

        assert.strictEqual(data.get("subform.field1"), "meep");
    });
});
