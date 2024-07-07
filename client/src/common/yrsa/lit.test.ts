/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, expect, fixture, html } from "@open-wc/testing";
import { LitElement } from "lit";
import { customElement } from "lit/decorators.js";
import { SelectorController } from "./lit";
import { create, type IStore } from "./store";

type CounterState = {
    count: number;
    other: number;
    increase: () => void;
    increaseOther: () => void;
};

const counterStore = create(({ set }: IStore<CounterState>) => {
    return {
        count: 0,
        other: 0,
        increase: () => set(({ count }) => ({ count: count + 1 })),
        increaseOther: () => set(({ other }) => ({ other: other + 1 })),
    };
});

@customElement("yrsa-lit-test")
class TestElement extends LitElement {
    public renderCount = 0;

    private selector = new SelectorController(
        this,
        counterStore.select(({ count }) => ({ count })),
    );

    override render() {
        const { count } = this.selector.get();
        this.renderCount++;
        return html`count: ${count}`;
    }
}

suite("yrsa.lit", function () {
    setup(function () {
        counterStore.set(counterStore.getInitial());
    });

    test("basics", async function () {
        const el = await fixture<TestElement>(html`<yrsa-lit-test></yrsa-lit-test>`);
        await expect(el).shadowDom.equals("count: 0");
        assert.equal(el.renderCount, 1);

        const { increase, increaseOther } = counterStore.get();
        increase();

        await el.updateComplete;
        await expect(el).shadowDom.equals("count: 1", "modifying the state should update the element");
        assert.equal(el.renderCount, 2);

        increaseOther();
        await el.updateComplete;
        await expect(el).shadowDom.equals("count: 1");
        assert.equal(el.renderCount, 2, "modifying state that isn't selected shouldn't update the element");
    });

    test("re-attach", async function () {
        const el = await fixture<TestElement>(html`<yrsa-lit-test></yrsa-lit-test>`);
        await expect(el).shadowDom.equals("count: 0");

        const parent = el.parentElement;
        parent?.removeChild(el);

        const { increase } = counterStore.get();
        increase();

        await el.updateComplete;
        await expect(el).shadowDom.equals("count: 0", "should not update while disconnected");
        assert.equal(el.renderCount, 1);

        parent?.appendChild(el);

        await el.updateComplete;
        await expect(el).shadowDom.equals("count: 1", "should update when re-attached");
    });
});
