/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { eventSpy } from "@glimmer/common/testing/events";
import { click } from "@glimmer/common/testing/mouse";
import { assert, fixture, html } from "@open-wc/testing";
import { GlButton } from "./button";

suite("button", function () {
    test("basics", async function () {
        const el = await fixture<GlButton>(html`<gl-button>button</gl-button>`);
        assert.instanceOf(el, GlButton);

        const button = el.renderRoot.querySelector("button");
        assert.instanceOf(button, HTMLButtonElement);
        assert.equal(button?.type, "button", "should default to button type");
    });

    test("click", async function () {
        const el = await fixture<GlButton>(html`<gl-button>button</gl-button>`);
        assert.instanceOf(el, GlButton);
        const clickEvent = eventSpy(el, "click");

        await click(el);
        assert.isTrue(clickEvent.calledOnce);
    });

    test("disabled", async function () {
        const el = await fixture<GlButton>(html`<gl-button disabled>button</gl-button>`);
        assert.instanceOf(el, GlButton);
        const clickEvent = eventSpy(el, "click");

        await click(el);
        assert.isFalse(clickEvent.calledOnce);

        el.disabled = false;
        await click(el);
        assert.isTrue(clickEvent.calledOnce);
    });

    test("loading", async function () {
        const el = await fixture<GlButton>(html`<gl-button loading>button</gl-button>`);
        assert.instanceOf(el, GlButton);
        const clickEvent = eventSpy(el, "click");

        await click(el);
        assert.isFalse(clickEvent.calledOnce, "should not be clickable while loading");

        el.loading = false;
        await click(el);
        assert.isTrue(clickEvent.calledOnce);
    });

    test("toggle", async function () {
        const el = await fixture<GlButton>(html`<gl-button toggle checked>toggle</gl-button>`);
        assert.instanceOf(el, GlButton);

        assert.isTrue(el.checked);

        await click(el);
        assert.isFalse(el.checked);
        await click(el);
        assert.isTrue(el.checked);
    });

    test("form submit", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form><input name="field1" value="example" /><gl-button type="submit">submit</gl-button></form>`,
        );
        const el = form.querySelector<GlButton>("gl-button")!;
        assert.strictEqual(el?.form, form);
        const submitEvent = eventSpy(form, "submit", true);

        await click(el);
        assert.isTrue(submitEvent.calledOnce);

        // Try again with disabled.
        submitEvent.resetHistory();
        el.disabled = true;
        await click(el);
        assert.isFalse(submitEvent.calledOnce, "should not submit when disabled");

        // Try again with loading.
        submitEvent.resetHistory();
        el.disabled = false;
        el.loading = true;
        await click(el);
        assert.isFalse(submitEvent.calledOnce, "should not submit when loading");
    });
});
