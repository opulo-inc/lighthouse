/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, customElement } from "@glimmer/base/lit";
import { assert, fixture, html, oneEvent } from "@open-wc/testing";
import { click } from "../testing/mouse";
import { HasMultiSelection, HasSingleSelection, IsSelectable } from "./selectable";

@customElement("test-single-selection")
class TestSingleSelection extends HasSingleSelection(LitElement) {
    protected override render(): unknown {
        return html`<slot></slot>`;
    }
}

@customElement("test-multi-selection")
class TestMultiSelection extends HasMultiSelection(LitElement) {
    protected override render(): unknown {
        return html`<slot></slot>`;
    }
}

@customElement("test-selectable")
class TestSelectable extends IsSelectable(LitElement) {
    protected override render(): unknown {
        return html`${this.value}`;
    }
}

suite("selectable", function () {
    suite("HasSingleSelection", function () {
        test("nothing selected", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            // Nothing selected by default
            assert.equal(el.selected, "");
            assert.isNull(el.selectedItem);

            // But there should be three items
            assert.lengthOf(el.items, 3);
        });
        test("initial selected set", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection selected="2">
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.strictEqual(el.selectedItem, el.items[1]);
            assert.instanceOf(el.selectedItem, TestSelectable);
            assert.isTrue(el.items[1]?.selected);
        });
        test("initial selected set on item", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2" selected></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.strictEqual(el.selectedItem, el.items[1]);
            assert.isTrue(el.items[1]?.selected);
        });
        test("select by click", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            const changed = oneEvent(el, "change", false);
            await click(el.items[1]!);

            // wait for the changed event
            const event = await changed;
            assert.equal(event.target, el);

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.strictEqual(el.selectedItem, el.items[1]);
            assert.isTrue(el.items[1]?.selected);

            // Change the selection
            await click(el.items[2]!);
            assert.equal(el.selected, "3");
            assert.strictEqual(el.selectedItem, el.items[2]);
            assert.isTrue(el.items[2]?.selected);
            assert.isFalse(el.items[1]?.selected);
        });
        test("select by selected", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            el.selected = "2";

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.strictEqual(el.selectedItem, el.items[1]);
            assert.isTrue(el.items[1]?.selected);

            // Change the selection
            el.selected = "3";
            assert.equal(el.selected, "3");
            assert.strictEqual(el.selectedItem, el.items[2]);
            assert.isTrue(el.items[2]?.selected);
            assert.isFalse(el.items[1]?.selected);
        });
        test("select by selectedItem", async function () {
            const el = await fixture<TestSingleSelection>(
                html`<test-single-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-single-selection>`,
            );

            el.selectedItem = el.items[1]!;

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.strictEqual(el.selectedItem, el.items[1]);
            assert.isTrue(el.items[1]?.selected);

            // Change the selection
            el.selectedItem = el.items[2]!;
            assert.equal(el.selected, "3");
            assert.strictEqual(el.selectedItem, el.items[2]);
            assert.isTrue(el.items[2]?.selected);
            assert.isFalse(el.items[1]?.selected);
        });
    });
    suite("HasMultiSelection", function () {
        test("nothing selected", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-multi-selection>`,
            );

            // Nothing selected by default
            assert.equal(el.selected, "");
            assert.isEmpty(el.selectedItems);

            // But there should be three items
            assert.lengthOf(el.items, 3);
        });
        test("initial selected set", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection selected="2">
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-multi-selection>`,
            );

            // The second item should be selected
            assert.equal(el.selected, "2");
            assert.sameMembers(el.selectedItems, [el.items[1]]);
            assert.isTrue(el.items[1]?.selected);
        });
        test("initial selected set on items", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2" selected></test-selectable>
                    <test-selectable value="3" selected></test-selectable>
                </test-multi-selection>`,
            );

            // The second and third items should be selected, but el.selected
            // just returns the first one.
            assert.equal(el.selected, "2");
            assert.sameMembers(el.selectedItems, [el.items[1], el.items[2]]);
            assert.isFalse(el.items[0]?.selected);
            assert.isTrue(el.items[1]?.selected);
            assert.isTrue(el.items[2]?.selected);
        });
        test("select by click", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-multi-selection>`,
            );

            // Select the second item
            await click(el.items[1]!);
            assert.equal(el.selected, "2");
            assert.sameMembers(el.selectedItems, [el.items[1]]);
            assert.isTrue(el.items[1]?.selected);

            // Select the third item
            await click(el.items[2]!);
            assert.sameMembers(el.selectedItems, [el.items[1], el.items[2]]);
            assert.isTrue(el.items[2]?.selected);

            // Deselect the second item
            await click(el.items[1]!);
            assert.sameMembers(el.selectedItems, [el.items[2]]);
            assert.isFalse(el.items[1]?.selected);
        });
        test("select by selected", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-multi-selection>`,
            );

            // Select the second item
            el.selected = "2";
            assert.equal(el.selected, "2");
            assert.sameMembers(el.selectedItems, [el.items[1]]);
            assert.isTrue(el.items[1]?.selected);

            // Change the selection
            el.selected = "3";
            assert.equal(el.selected, "3");
            assert.sameMembers(el.selectedItems, [el.items[2]]);
            assert.isTrue(el.items[2]?.selected);
            assert.isFalse(el.items[1]?.selected);
        });
        test("select by selectedItems", async function () {
            const el = await fixture<TestMultiSelection>(
                html`<test-multi-selection>
                    <test-selectable value="1"></test-selectable>
                    <test-selectable value="2"></test-selectable>
                    <test-selectable value="3"></test-selectable>
                </test-multi-selection>`,
            );

            // Select second tiem
            el.selectedItems = [el.items[1]!];
            assert.equal(el.selected, "2");
            assert.sameMembers(el.selectedItems, [el.items[1]]);
            assert.isTrue(el.items[1]?.selected);

            // Change the selection
            el.selectedItems = [el.items[1]!, el.items[2]!];
            assert.sameMembers(el.selectedItems, [el.items[1], el.items[2]]);
            assert.isTrue(el.items[1]?.selected);
            assert.isTrue(el.items[2]?.selected);
        });
    });
});
