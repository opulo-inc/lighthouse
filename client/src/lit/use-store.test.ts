/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Store } from "@glimmer/common/store";
import { assert, expect, fixture, html } from "@open-wc/testing";
import Sinon from "sinon";
import { LitElement, customElement } from "./aliases";

import { useStore } from "./use-store";

interface ExampleState {
    value: string;
    other?: string;
}

class ExampleStore extends Store<ExampleState> {}

@customElement("test-use-store")
class TestUseStore extends LitElement {
    @useStore()
    store?: ExampleStore | null;

    protected override render(): unknown {
        const { value } = this.store?.state ?? {};

        return html`${value ?? "undefined"}`;
    }
}

@customElement("test-use-store-watched-keys")
class TestUseStoreWatchedKeys extends LitElement {
    @useStore({ watchedKeys: ["other"] })
    store?: ExampleStore | null;

    protected override render(): unknown {
        const { other } = this.store?.state ?? {};

        return html`${other ?? "undefined"}`;
    }
}

suite("lit.@useStore", function () {
    test("no initial store", async function () {
        const el = await fixture<TestUseStore>(html`<test-use-store></test-use-store>`);
        await expect(el).shadowDom.equals("undefined", "initial value should be undefined");
    });

    test("set store via html property", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!", "initial value should be set");
    });

    test("set store after creation", async function () {
        const el = await fixture<TestUseStore>(html`<test-use-store></test-use-store>`);

        const store = new ExampleStore({ value: "hello!" });
        el.store = store;

        await el.updateComplete;
        await expect(el).shadowDom.equals("hello!", "setting the store should cause an update");
    });

    test("change store", async function () {
        const store1 = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store1}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        const store2 = new ExampleStore({ value: "world!" });
        el.store = store2;

        await el.updateComplete;
        await expect(el).shadowDom.equals("world!", "changing to a different store should cause an update");
    });

    test("set store to same value", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        const spy = Sinon.spy(el, "requestUpdate");
        el.store = store;

        await el.updateComplete;
        assert.isFalse(spy.called, "setting store property to the same value should not cause an update");
    });

    test("unset store", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        el.store = null;

        await el.updateComplete;
        await expect(el).shadowDom.equals("undefined", "unsetting the store should cause an update");
    });

    test("store state change", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        store.state = { value: "meep!" };

        await el.updateComplete;
        await expect(el).shadowDom.equals("meep!", "changing the store's state should cause an update");
    });

    test("store state change with watched keys", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStoreWatchedKeys>(
            html`<test-use-store-watched-keys .store=${store}></test-use-store-watched-keys>`,
        );
        await expect(el).shadowDom.equals("undefined");

        const spy = Sinon.spy(el, "requestUpdate");
        store.state = { value: "meep!" };

        await el.updateComplete;
        assert.isFalse(spy.called, "changing a non-watched key should not cause an update");

        store.state = { other: "meep!" };
        await el.updateComplete;
        await expect(el).shadowDom.equals("meep!", "changing a watched key should cause an update");
    });

    test("detach listener", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        el.store = null;
        await el.updateComplete;

        const spy = Sinon.spy(el, "requestUpdate");
        store.state = { value: "detached" };

        await el.updateComplete;
        await expect(el).shadowDom.equals("undefined", "changing a detatched store should not cause an update");
        assert.isFalse(spy.called, "a detached store should not cause an element update");
    });

    test("re-attach", async function () {
        const store = new ExampleStore({ value: "hello!" });
        const el = await fixture<TestUseStore>(html`<test-use-store .store=${store}></test-use-store>`);
        await expect(el).shadowDom.equals("hello!");

        const parent = el.parentElement;
        parent?.removeChild(el);

        store.state = { value: "world!" };

        await expect(el).shadowDom.equals("hello!", "should not update while disconnected");

        parent?.appendChild(el);

        await el.updateComplete;
        await expect(el).shadowDom.equals("world!", "should update when re-attached");
    });
});
