/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { fixture, html } from "@open-wc/testing";
import { assert } from "chai";
import { LitElement, customElement } from "./aliases";
import { HasElementInternals, internals } from "./element-internals";

@customElement("test-element-internals")
class TestElementInternals extends HasElementInternals(LitElement) {}

suite("lit.MixinElementInternals", function () {
    test("[internals]", async function () {
        const el = await fixture<TestElementInternals>(html`<test-element-internals></test-element-internals>`);
        assert.instanceOf(el[internals], ElementInternals);
    });
});
