/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { getFormData } from "@glimmer/lit/forms";
import { assert, fixture, html } from "@open-wc/testing";
import { GlSlider } from "./slider";

suite("range", function () {
    test("basics", async function () {
        const el = await fixture<GlSlider>(html`<gl-slider></gl-slider>`);
        assert.instanceOf(el, GlSlider);
        assert.equal(el.name, "");
        assert.equal(el.role, "slider");
        assert.equal(el.min, 0);
        assert.equal(el.max, 100);
        assert.equal(el.value, 0);
        assert.equal(el.step, 1);
    });

    test("basic properties", async function () {
        const el = await fixture<GlSlider>(html`<gl-slider min="10" max="50" step="2" value="48"></gl-slider>`);
        assert.equal(el.min, 10);
        assert.equal(el.max, 50);
        assert.equal(el.step, 2);
        assert.equal(el.value, 48);
    });

    test("getFormData() compatibility", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form>
                <gl-slider name="range" value="42"></gl-slider>
            </form>`,
        );

        assert.deepEqual(getFormData(form), {
            range: 42,
        });
    });
});
