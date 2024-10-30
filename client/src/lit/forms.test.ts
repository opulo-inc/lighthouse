/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, fixture, html } from "@open-wc/testing";
import { getFormData } from "./forms";

suite("lit.forms", function () {
    suite(".getFormData()", function () {
        test("standard elements", async function () {
            const form = await fixture<HTMLFormElement>(html`
                <form>
                    <!-- basics -->
                    <input type="text" name="text" value="text value" />
                    <input type="text" value="missing name" />
                    <input type="text" name="disabled" disabled value="disabled value" />
                    <input type="text" name="readonly" readonly value="readonly value" />
                    <input type="text" name="empty_text" />
                    <!-- buttons -->
                    <input type="button" name="input_button" value="button" />
                    <input type="reset" name="input_reset" value="reset" />
                    <input type="submit" name="input_submit" value="submit" />
                    <input type="image" name="input_image" value="image button" />
                    <button name="button" value="button"></button>
                    <!-- numeric inputs -->
                    <input type="number" name="number" value="123" />
                    <input type="range" name="range" value="50" />
                    <!-- radio inputs -->
                    <input type="radio" name="radio" value="a" />
                    <input type="radio" name="radio" value="b" />
                    <input type="radio" name="radio" value="c" checked />
                    <input type="radio" name="radio_unchecked" value="a" />
                    <input type="radio" name="radio_unchecked" value="b" />
                    <input type="radio" name="radio_unchecked" value="c" />
                    <!-- checkbox inputs -->
                    <input type="checkbox" name="checkbox_checked" checked />
                    <input type="checkbox" name="checkbox_unchecked" />
                    <input type="checkbox" name="checkbox_checked_value" checked value="checkbox" />
                    <!-- select -->
                    <select name="select_implicit">
                        <option value="a"></option>
                        <option value="b"></option>
                    </select>
                    <select name="select_explicit">
                        <option value="a"></option>
                        <option value="b" selected></option>
                    </select>
                </form>
            `);

            assert.deepEqual(getFormData(form), {
                text: "text value",
                readonly: "readonly value",
                empty_text: "",
                number: 123,
                range: 50,
                radio: "c",
                checkbox_checked: true,
                checkbox_unchecked: false,
                checkbox_checked_value: true,
                select_implicit: "a",
                select_explicit: "b",
            });

            // Don't convert number fields.
            assert.deepEqual(getFormData(form, { convertNumbers: false }), {
                text: "text value",
                readonly: "readonly value",
                empty_text: "",
                number: "123",
                range: "50",
                radio: "c",
                checkbox_checked: true,
                checkbox_unchecked: false,
                checkbox_checked_value: true,
                select_implicit: "a",
                select_explicit: "b",
            });

            // Don't convert checkboxes.
            assert.deepEqual(getFormData(form, { convertCheckboxes: false }), {
                text: "text value",
                readonly: "readonly value",
                empty_text: "",
                number: 123,
                range: 50,
                radio: "c",
                checkbox_checked: "on",
                checkbox_checked_value: "checkbox",
                select_implicit: "a",
                select_explicit: "b",
            });

            // Include disabled fields
            assert.deepEqual(getFormData(form, { includeDisabled: true }), {
                text: "text value",
                readonly: "readonly value",
                disabled: "disabled value",
                empty_text: "",
                number: 123,
                range: 50,
                radio: "c",
                checkbox_checked: true,
                checkbox_unchecked: false,
                checkbox_checked_value: true,
                select_implicit: "a",
                select_explicit: "b",
            });
        });

        test("merge repeated", async function () {
            const form = await fixture<HTMLFormElement>(html`
                <form>
                    <input type="text" name="text" value="a" />
                    <input type="text" name="text" value="b" />
                    <input type="text" name="text" value="c" />
                    <input type="number" name="number" value="1" />
                    <input type="number" name="number" value="2" />
                    <input type="number" name="number" value="3" />
                </form>
            `);

            assert.deepEqual(getFormData(form), {
                text: ["a", "b", "c"],
                number: [1, 2, 3],
            });

            assert.deepEqual(getFormData(form, { mergeRepeated: false }), {
                text: "c",
                number: 3,
            });
        });
        test("unflatten", async function () {
            const form = await fixture<HTMLFormElement>(html`
                <form>
                    <input type="text" name="root.a" value="a" />
                    <input type="text" name="root.b" value="b" />
                    <input type="text" name="root.c.a" value="c.a" />
                    <input type="text" name="root.c.b" value="c.b" />
                </form>
            `);

            assert.deepEqual(getFormData(form), {
                root: {
                    a: "a",
                    b: "b",
                    c: {
                        a: "c.a",
                        b: "c.b",
                    },
                },
            });
            assert.deepEqual(getFormData(form, { unflatten: false }), {
                "root.a": "a",
                "root.b": "b",
                "root.c.a": "c.a",
                "root.c.b": "c.b",
            });
        });
    });
});
