/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */
import { getFormData } from "@glimmer/lit/forms";
import { assert, fixture, html } from "@open-wc/testing";
import { GlCombobox } from "./combobox";

suite("combobox", function () {
    test("basics", async function () {
        const el = await fixture<GlCombobox>(html`<gl-combobox></gl-combobox>`);
        assert.instanceOf(el, GlCombobox);
        assert.equal(el.name, "");
        assert.equal(el.role, "combobox");
    });

    test("getFormData() compatibility", async function () {
        const form = await fixture<HTMLFormElement>(
            html`<form>
                <gl-combobox name="no_selection">
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="1">1</gl-menu-item>
                </gl-combobox>
                <gl-combobox name="value_set" value="1">
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="1">1</gl-menu-item>
                </gl-combobox>
                <gl-combobox name="disabled" value="1" disabled>
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="1">1</gl-menu-item>
                </gl-combobox>
                <gl-combobox name="readonly" value="1" readonly>
                    <gl-menu-item value="0">0</gl-menu-item>
                    <gl-menu-item value="1">1</gl-menu-item>
                </gl-combobox>
            </form>`,
        );

        assert.deepEqual(getFormData(form), {
            no_selection: "",
            value_set: "1",
            readonly: "1",
        });
    });
});
