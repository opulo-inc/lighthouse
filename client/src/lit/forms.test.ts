/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, fixture, html } from "@open-wc/testing";
import { getFormData, predicates } from "./forms";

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

    suite(".predicates", function () {
        async function makeFixtures() {
            return {
                div: await fixture(html`<div>hello!</div>`),
                inputNoName: await fixture(html`<input />`),
                input: await fixture(html`<input name="input" />`),
                inputRequired: await fixture(html`<input name="input" required />`),
                inputAriaRequired: await fixture(html`<input name="input" aria-required="true" />`),
                inputDisabled: await fixture(html`<input name="input" disabled />`),
                inputAriaDisabled: await fixture(html`<input name="input" aria-disabled="true" />`),
                inputSubmit: await fixture(html`<input name="button" type="submit" />`),
                inputReset: await fixture(html`<input name="button" type="reset" />`),
                inputNumber: await fixture(html`<input name="number" type="number" />`),
                inputRange: await fixture(html`<input name="number" type="range" />`),
                inputRadio: await fixture(html`<input name="radio" type="radio" />`),
                inputCheckbox: await fixture(html`<input name="checkbox" type="checkbox" />`),
                button: await fixture(html`<button name="button"></button>`),
                buttonSubmit: await fixture(html`<button name="button" type="submit"></button>`),
                buttonDisabled: await fixture(html`<button name="button" disabled></button>`),
                select: await fixture(
                    html`<select name="select">
                        <option value="a"></option>
                    </select>`,
                ),
                selectRequired: await fixture(
                    html`<select name="select" required>
                        <option value="a"></option>
                    </select>`,
                ),
                selectDisabled: await fixture(
                    html`<select name="select" disabled>
                        <option value="a"></option>
                    </select>`,
                ),
                selectMultiple: await fixture(
                    html`<select name="select" multiple>
                        <option value="a"></option>
                    </select>`,
                ),
            };
        }

        function testPredicate(
            predicate: (control: Element) => boolean,
            fixtures: Record<string, Element>,
            expected: Element[],
        ) {
            const trueSet = new Set(expected);
            const allSet = new Set(Object.values(fixtures));

            for (const el of trueSet) {
                assert.isTrue(predicate(el), `${el.outerHTML} should pass ${predicate.name}`);
            }
            for (const el of allSet) {
                if (trueSet.has(el)) {
                    continue;
                }
                assert.isFalse(predicate(el), `${el.outerHTML} should fail ${predicate.name}`);
            }
        }

        test("isParticipating()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isParticipating, f, [
                f.input,
                f.inputRequired,
                f.inputAriaRequired,
                f.inputDisabled,
                f.inputAriaDisabled,
                f.inputSubmit,
                f.inputReset,
                f.inputNumber,
                f.inputRange,
                f.button,
                f.buttonDisabled,
                f.buttonSubmit,
                f.inputRadio,
                f.inputCheckbox,
                f.select,
                f.selectDisabled,
                f.selectRequired,
                f.selectMultiple,
            ]);
        });

        test("isConstraintValidation()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isConstraintValidation, f, [
                f.inputNoName,
                f.input,
                f.inputRequired,
                f.inputAriaRequired,
                f.inputDisabled,
                f.inputAriaDisabled,
                f.inputSubmit,
                f.inputReset,
                f.inputNumber,
                f.inputRange,
                f.button,
                f.buttonDisabled,
                f.buttonSubmit,
                f.inputRadio,
                f.inputCheckbox,
                f.select,
                f.selectDisabled,
                f.selectRequired,
                f.selectMultiple,
            ]);
        });

        test("isDisabled()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isDisabled, f, [
                f.inputDisabled,
                f.inputAriaDisabled,
                f.buttonDisabled,
                f.selectDisabled,
            ]);
        });

        test("isRequired()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isRequired, f, [f.inputRequired, f.inputAriaRequired, f.selectRequired]);
        });

        test("isButton()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isButton, f, [
                f.inputSubmit,
                f.inputReset,
                f.button,
                f.buttonDisabled,
                f.buttonSubmit,
                f.inputSubmit,
            ]);
        });

        test("isNumber()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isNumber, f, [f.inputRange, f.inputNumber]);
        });

        test("isRadio()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isRadio, f, [f.inputRadio]);
        });

        test("isCheckbox()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isCheckbox, f, [f.inputCheckbox]);
        });

        test("isSelect()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isSelect, f, [f.select, f.selectDisabled, f.selectRequired, f.selectMultiple]);
        });

        test("isSingleSelect()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isSingleSelect, f, [f.select, f.selectDisabled, f.selectRequired]);
        });

        test("isMultipleSelect()", async function () {
            const f = await makeFixtures();
            testPredicate(predicates.isMultipleSelect, f, [f.selectMultiple]);
        });
    });
});
