/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { eventSpy } from "@glimmer/common/testing/events";
import { click } from "@glimmer/common/testing/mouse";
import { getFormData } from "@glimmer/lit/forms";
import { assert, fixture, html } from "@open-wc/testing";
import { sendKeys, sendMouse } from "@web/test-runner-commands";
import "../button";
import { GlButton } from "../button/button";
import { GlTextInput } from "./text-input";

async function typeValue(el: GlTextInput, value: string) {
    el.focus();
    assert.equal(document.activeElement, el);
    await sendKeys({ type: value });
    await sendMouse({ type: "click", position: [1000, 1000] });
}

suite("text-input", function () {
    test("basics", async function () {
        const el = await fixture<GlTextInput>(html`<gl-text-input></gl-text-input>`);
        assert.instanceOf(el, GlTextInput);

        const input = el.renderRoot.querySelector("input");
        assert.instanceOf(input, HTMLInputElement);

        assert.equal(input?.type, "text", "should default to text");
    });

    test("initial value", async function () {
        const el = await fixture<GlTextInput>(html`<gl-text-input value="initial"></gl-text-input>`);

        assert.equal(el.value, "initial");
    });

    test("user input", async function () {
        const el = await fixture<GlTextInput>(html`<gl-text-input></gl-text-input>`);

        const inputEvent = eventSpy(el, "input");
        const changeEvent = eventSpy(el, "change");

        await typeValue(el, "example");

        assert.equal(el.value, "example");
        assert.isTrue(inputEvent.called);
        assert.isTrue(changeEvent.called, "change should be called when the element loses focus");
    });

    test("form data", async function () {
        const form = await fixture<HTMLFormElement>(html`<form><gl-text-input name="field1"></gl-text-input></form>`);
        const el = form.querySelector<GlTextInput>("gl-text-input")!;

        assert.strictEqual(el?.form, form);

        assert.equal(new FormData(form).get("field1"), "");

        el.value = "example value";
        assert.equal(new FormData(form).get("field1"), "example value");
    });

    test("form submit on enter", async function () {
        const form = await fixture<HTMLFormElement>(html`<form><gl-text-input name="field1"></gl-text-input></form>`);
        const el = form.querySelector<GlTextInput>("gl-text-input")!;

        const submitEvent = eventSpy(form, "submit", true);

        el.value = "example";
        el.focus();
        await sendKeys({ press: "Enter" });

        assert.isTrue(submitEvent.called);
    });

    test("form reset", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form><gl-text-input name="field1" value="example" default-value="default"></gl-text-input></form>`,
        );
        const el = form.querySelector<GlTextInput>("gl-text-input")!;

        form.reset();
        await el.updateComplete;

        assert.equal(el.value, "default");
    });

    test("form restore", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form><gl-text-input name="field1" value="example"></gl-text-input></form>`,
        );
        const el = form.querySelector<GlTextInput>("gl-text-input")!;

        el.formStateRestoreCallback("restored", "restore");
        await el.updateComplete;

        assert.equal(el.value, "restored");
    });

    test("required and validation", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form><gl-text-input name="field1" required></gl-text-input></form>`,
        );
        const el = form.querySelector<GlTextInput>("gl-text-input")!;
        const invalidEvent = eventSpy(el, "invalid");

        assert.isTrue(el.willValidate);
        assert.isFalse(el.reportValidity());
        assert.isFalse(el.checkValidity());
        assert.isNotEmpty(el.validationMessage);
        assert.isTrue(invalidEvent.called);

        const validity = el.validity;
        assert.isTrue(validity.valueMissing);

        // Enter a value, revalidate
        await typeValue(el, "example");

        assert.isTrue(el.reportValidity());
        assert.isTrue(el.checkValidity());
        assert.isEmpty(el.validationMessage);
    });

    test("toggles", async function () {
        const el = await fixture<GlTextInput>(
            html`<gl-text-input value="example">
                <gl-button name="case" toggle icon="match_case"></gl-button>
                <gl-button name="regex" toggle icon="regular_expression"></gl-button
            ></gl-text-input>`,
        );

        const changeEvent = eventSpy(el, "change");
        const caseBtn = el.querySelector<GlButton>(`gl-button[name="case"]`)!;

        let toggles = el.toggles;
        assert.isFalse(toggles.get("case"));
        assert.isFalse(toggles.get("regex"));

        // Click with emulated user input
        await click(caseBtn);

        toggles = el.toggles;
        assert.isTrue(toggles.get("case"));
        assert.isFalse(toggles.get("regex"));
        assert.isTrue(changeEvent.calledOnce);

        // Change with DOM API
        caseBtn.checked = false;

        toggles = el.toggles;
        assert.isFalse(toggles.get("case"));
        assert.isFalse(toggles.get("regex"));
        assert.isTrue(changeEvent.calledOnce, "change should not fire when using DOM APIs");
    });

    test("getFormData() compatibility", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form>
                <gl-text-input name="a" value="a"></gl-text-input>
                <gl-text-input type="number" name="b" value="123"></gl-text-input>
                <gl-text-input name="disabled" value="disabled" disabled></gl-text-input>
                <gl-text-input name="c"></gl-text-input>
            </form>`,
        );

        assert.deepEqual(getFormData(form), {
            a: "a",
            b: 123,
            c: "",
        });
    });

    test("value and valueAsNumber setter", async function () {
        const el = await fixture<GlTextInput>(html`<gl-text-input type="number" value="123"></gl-text-input>`);

        el.valueAsNumber = 456;
        assert.equal(el.value, "456", "should update the value synchronously");
        assert.equal(el.valueAsNumber, 456, "should update the value synchronously");

        el.value = "789";
        assert.equal(el.value, "789", "should update the value synchronously");
        assert.equal(el.valueAsNumber, 789, "should update the value synchronously");
    });
});
