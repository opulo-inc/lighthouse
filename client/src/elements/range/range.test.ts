/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { getFormData } from "@glimmer/lit/forms";
import { assert, fixture, html } from "@open-wc/testing";
import { GlRange } from "./range";

suite("range", function () {
    test("basics", async function () {
        const el = await fixture<GlRange>(html`<gl-range></gl-range>`);
        assert.instanceOf(el, GlRange);
        assert.equal(el.name, "");
        assert.equal(el.role, "slider");
        assert.equal(el.min, 0);
        assert.equal(el.max, 100);
        assert.equal(el.value, 0);
        assert.equal(el.step, 1);
    });

    test("basic properties", async function () {
        const el = await fixture<GlRange>(html`<gl-range min="10" max="50" step="2" value="48"></gl-range>`);
        assert.equal(el.min, 10);
        assert.equal(el.max, 50);
        assert.equal(el.step, 2);
        assert.equal(el.value, 48);
    });
    test("getFormData() compatibility", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form>
                <gl-range name="range" value="42"></gl-range>
            </form>`,
        );

        assert.deepEqual(getFormData(form), {
            range: 42,
        });
    });
});
