/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { Emitter } from "@glimmer/base/events";
import { expect, fixture, html } from "@open-wc/testing";
import { LitElement, customElement } from "./aliases";
import { externalState, type StateChangeEventData } from "./external-state";

interface ExampleState {
    value: string;
}

let exampleState: ExampleState | undefined = undefined;

function getExampleState() {
    return exampleState;
}

const exampleStateChangeEmitter = new Emitter<StateChangeEventData<ExampleState>>();
const exampleStateChange = exampleStateChangeEmitter.event;

@customElement("test-external-state")
class TestExternalState extends LitElement {
    @externalState({ get: getExampleState, subscribe: exampleStateChange }, "value")
    state?: ExampleState;

    protected override render(): unknown {
        return html`${this.state ?? "undefined"}`;
    }
}

suite("base.lit.external-state", function () {
    test("@externalState", async function () {
        const el = await fixture<TestExternalState>(html`<test-external-state></test-external-state>`);

        await el.updateComplete;
        await expect(el).shadowDom.equals("undefined", "initial value should be undefined");

        exampleState = { value: "hello!" };
        exampleStateChangeEmitter.fire({ state: exampleState, changedKeys: new Set(["value"]) });
        await el.updateComplete;
        await expect(el).shadowDom.equals("hello!", "should have caused the value to update");
    });
});
