/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { eventSpy } from "@glimmer/common/testing/events";
import { click } from "@glimmer/common/testing/mouse";
import { getFormData } from "@glimmer/lit/forms";
import { assert, fixture, html } from "@open-wc/testing";
import { GlSwitch } from "./switch";

suite("switch", function () {
    test("basics", async function () {
        const el = await fixture<GlSwitch>(html`<gl-switch></gl-switch>`);
        assert.instanceOf(el, GlSwitch);
        assert.equal(el.name, "");
        assert.isFalse(el.checked);
        assert.equal(el.role, "switch");
    });

    test("initial checked", async function () {
        const el = await fixture<GlSwitch>(html`<gl-switch checked></gl-switch>`);
        assert.isTrue(el.checked);
    });

    test("user input", async function () {
        const el = await fixture<GlSwitch>(html`<gl-switch></gl-switch>`);
        const changeEvent = eventSpy(el, "change");

        await click(el.shadowRoot!.querySelector(`[part="control"]`)!);

        assert.isTrue(el.checked);
        assert.isTrue(changeEvent.called);
    });

    test("getFormData() compatibility", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form>
                <gl-switch name="off"></gl-switch>
                <gl-switch name="on" checked></gl-switch>
            </form>`,
        );

        assert.deepEqual(getFormData(form), {
            on: true,
            off: false,
        });
    });
});
