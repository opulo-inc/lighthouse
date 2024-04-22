/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, fixture, html } from "@open-wc/testing";
import { LitElement } from "lit";
import { customElement, property } from "lit/decorators.js";
import { IsWatchable, watch } from "./watch";

@customElement("test-is-watchable")
class TestIsWatchable extends IsWatchable(LitElement) {
    @property() value = "";

    changeCalls: [string, string][] = [];

    @watch("value", { afterFirstUpdate: true })
    handleValueChange(prev: string, next: string): void {
        this.changeCalls.push([prev, next]);
    }
}

suite("base.lit.watch", function () {
    test("IsWatchable", async function () {
        const el = await fixture<TestIsWatchable>(html`<test-is-watchable></test-is-watchable>`);

        assert.equal(el.value, "");
        assert.deepEqual(el.changeCalls, []);

        el.value = "hello!";
        await el.updateComplete;

        assert.equal(el.value, "hello!");
        assert.deepEqual(el.changeCalls.at(-1), ["", "hello!"]);

        el.value = "world!";
        await el.updateComplete;

        assert.equal(el.value, "world!");
        assert.deepEqual(el.changeCalls.at(-1), ["hello!", "world!"]);
    });
});
