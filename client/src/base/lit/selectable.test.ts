/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, customElement } from "@glimmer/base/lit";
import { assert, fixture, html, oneEvent } from "@open-wc/testing";
import { click } from "../testing/mouse";
import { HasSingleSelection, IsSelectable } from "./selectable";

@customElement("test-single-selection")
class TestSingleSelection extends HasSingleSelection(LitElement) {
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
        test("initial selected set on parent", async function () {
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
        test("select by parent.selected", async function () {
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
        test("select by parent.selectedItem", async function () {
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
});
