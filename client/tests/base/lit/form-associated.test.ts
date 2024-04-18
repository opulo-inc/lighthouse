/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import sinon from "sinon";
import { assert } from "chai";
import { customElement, property } from "lit/decorators.js";
import { IsFormAssociated, getFormValue } from "../../../src/base/lit/form-associated";
import { LitElement } from "lit";
import { html, fixture } from "@open-wc/testing";

@customElement("test-form-associated")
class TestFormAssociated extends IsFormAssociated(LitElement) {
    /* Declaration required since TypeScript can't grok static mixins. See https://github.com/microsoft/TypeScript-Website/issues/581 */
    static formAssociated: boolean;

    @property() value = "";

    override [getFormValue]() {
        return this.value;
    }
}

async function setupBare() {
    const el = await fixture<TestFormAssociated>(html`<test-form-associated></test-form-associated>`);
    return { el };
}
async function setupWrapped() {
    const form = await fixture<HTMLFormElement>(html`<form><test-form-associated></test-form-associated></form>`);
    // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
    const el = form.querySelector<TestFormAssociated>("test-form-associated")!;
    return { form, el };
}

suite("base.lit.form-associated", function () {
    test(".formAssociated", async function () {
        const { el } = await setupBare();
        const cls = el.constructor as typeof TestFormAssociated;
        assert.isTrue(cls.formAssociated);
    });

    test(".form", async function () {
        const { el: bare } = await setupBare();
        assert.isNull(bare.form, "should be null with no containing form");

        const { form, el: wrapped } = await setupWrapped();
        assert.strictEqual(wrapped.form, form, "should be the containing form");
    });

    suite(".label", function () {
        test("no labels", async function () {
            const { el } = await setupBare();
            assert.instanceOf(el.labels, NodeList);
            assert.lengthOf(el.labels, 0);
        });
        test("parent label", async function () {
            const { el } = await setupBare();
            const label = await fixture(html`<label>${el}</label>`);

            assert.lengthOf(el.labels, 1);
            assert.strictEqual(el.labels[0], label);
        });
        test("id label", async function () {
            const { el } = await setupBare();
            el.id = "test-element";

            const root = await fixture(html`<div><label for="test-element"></label>${el}</div>`);
            const label = root.querySelector("label");

            assert.lengthOf(el.labels, 1);
            assert.strictEqual(el.labels[0], label);
        });
        test("multiple labels", async function () {
            const { el } = await setupBare();
            el.id = "test-element";

            await fixture(
                html`<div>
                    <label id="1" for="test-element"></label><label id="2" for="test-element"></label
                    ><label id="3">${el}</label>
                </div>`,
            );

            assert.lengthOf(el.labels, 3);
        });
    });

    suite(".name", function () {
        test("default", async function () {
            const { el } = await setupBare();
            assert.equal(el.name, "", "should be empty string by default");
        });
        test("attribute", async function () {
            const { el } = await setupBare();
            el.setAttribute("name", "test-field");
            assert.equal(el.name, "test-field", "should reflect the name attribute");
        });
        test("empty", async function () {
            const { el } = await setupBare();
            el.name = "";
            assert.isTrue(el.hasAttribute("name"));
            assert.equal(el.getAttribute("name"), "");
        });
        test("sync", async function () {
            const { el } = await setupBare();
            el.name = "test-field";
            assert.equal(el.getAttribute("name"), "test-field", "should set name synchronously");
        });
        test("requestUpdate", async function () {
            const { el } = await setupBare();
            const spy = sinon.spy(el, "requestUpdate");
            el.name = "test-field";
            assert.isTrue(spy.called, "should request update when name is changed");
        });
    });

    suite(".disabled", function () {
        test("default", async function () {
            const { el } = await setupBare();
            assert.isFalse(el.disabled, "should be false by default");
        });
        test("attribute", async function () {
            const { el } = await setupBare();
            el.setAttribute("disabled", "");
            assert.isTrue(el.disabled, "should be true if the attribute is set");

            el.disabled = false;
            assert.isFalse(el.hasAttribute("disabled"), "should remove the disabled attribute when set to false");
        });
        test("sync", async function () {
            const { el } = await setupBare();
            el.disabled = true;
            assert.isTrue(el.hasAttribute("disabled"), "should set disabled synchronously");
        });
        test("requestUpdate", async function () {
            const { el } = await setupBare();
            const spy = sinon.spy(el, "requestUpdate");
            el.disabled = true;
            assert.isTrue(spy.called, "should request update when disabled is changed");
        });
    });

    suite("[getFormValue]", function () {
        test("no name", async function () {
            const { el, form } = await setupWrapped();
            el.value = "meep";
            const data = new FormData(form);
            assert.lengthOf(Array.from(data.entries()), 0, "should not add form data without a name");
        });
        test("sync", async function () {
            const { el, form } = await setupWrapped();
            el.name = "field";
            el.value = "meep";
            const data = new FormData(form);
            assert.strictEqual(data.get("field"), "meep");
        });
    });

    suite(".formDisabledCallback()", function () {
        test("changes .disabled", async function () {
            const { el } = await setupBare();

            el.formDisabledCallback(true);
            assert.isTrue(el.disabled);
            el.formDisabledCallback(false);
            assert.isFalse(el.disabled);
        });
        test("fieldset", async function () {
            const { el } = await setupBare();
            await fixture(html`<fieldset disabled>${el}</fieldset>`);
            assert.isTrue(el.disabled);
        });
    });
});
