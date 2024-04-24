/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert, expect, fixture, html, nextFrame } from "@open-wc/testing";
import { LitElement } from "lit";
import { customElement, property } from "lit/decorators.js";
import { LocationHashSource, RouteController } from "./route";

@customElement("test-route")
class TestRoute extends LitElement {
    router = new RouteController(this);

    @property({ attribute: false })
    setup: (e: TestRoute) => void = () => {};

    override connectedCallback(): void {
        this.setup?.(this);
        super.connectedCallback();
    }

    protected override render(): unknown {
        return html`${this.router.outlet()}`;
    }
}

suite("base.lit.route.RouteController", function () {
    test("empty", async function () {
        const el = await fixture<TestRoute>(html`<test-route></test-route>`);
        await expect(el).shadowDom.equals("");
    });
    test("fallback", async function () {
        const setup = (e: TestRoute) => {
            e.router.fallback = {
                render() {
                    return html`fallback`;
                },
            };
        };

        const el = await fixture<TestRoute>(html`<test-route .setup=${setup}></test-route>`);
        await expect(el).shadowDom.equals("fallback");
    });
    test("simple", async function () {
        const setup = (e: TestRoute) => {
            e.router.fallback = {
                render() {
                    return html`fallback`;
                },
            };
            e.router.add("/route-a", {
                render() {
                    return html`route-a`;
                },
            });
            e.router.add("/route-b", {
                render() {
                    return html`route-b`;
                },
            });
        };

        const el = await fixture<TestRoute>(html`<test-route .setup=${setup}></test-route>`);
        await expect(el).shadowDom.equals("fallback");

        await el.router.goto("/route-a");
        await expect(el).shadowDom.equals("route-a");

        await el.router.goto("/route-b");
        await expect(el).shadowDom.equals("route-b");
    });
    test("params", async function () {
        const setup = (e: TestRoute) => {
            e.router.add("/route-a", {
                render({ a, b }) {
                    return html`route-a: ${a} ${b}`;
                },
            });
        };

        const el = await fixture<TestRoute>(html`<test-route .setup=${setup}></test-route>`);
        await expect(el).shadowDom.equals("");

        await el.router.goto("/route-a", { a: "hello", b: "world" });
        await expect(el).shadowDom.equals("route-a: hello world");

        // Same route, different parameters, should still trigger a change.
        await el.router.goto("/route-a", { a: "hello", b: "you!" });
        await expect(el).shadowDom.equals("route-a: hello you!");
    });
    test("source", async function () {
        const source = new LocationHashSource();
        const setup = (e: TestRoute) => {
            e.router.source = source;
            e.router.add("/route-a", {
                render({ a, b }) {
                    return html`route-a: ${a} ${b}`;
                },
            });
            e.router.add("/route-b", {
                render() {
                    return html`route-b`;
                },
            });
        };

        const setHash = async (hash: string) => {
            window.location.hash = hash;
            window.dispatchEvent(new HashChangeEvent("hashchange", {}));
            await nextFrame();
            await el.updateComplete;
        };

        const el = await fixture<TestRoute>(html`<test-route .setup=${setup}></test-route>`);
        await expect(el).shadowDom.equals("");
        assert.equal(window.location.hash, "");

        await setHash("#/route-b");
        await expect(el).shadowDom.equals("route-b");
        assert.equal(el.router.current, "/route-b");

        await setHash("#/route-a?a=hello&b=world");
        await expect(el).shadowDom.equals("route-a: hello world");
        assert.equal(el.router.current, "/route-a");
        assert.deepEqual(el.router.currentParams, { a: "hello", b: "world" });

        // Same route, different parameters, should still trigger a change
        await setHash("#/route-a?a=hello&b=you");
        await expect(el).shadowDom.equals("route-a: hello you");
        assert.equal(el.router.current, "/route-a");
        assert.deepEqual(el.router.currentParams, { a: "hello", b: "you" });

        // Using goto() should change the hash
        await el.router.goto("/route-b");
        assert.equal(window.location.hash, "#/route-b");
        await el.router.goto("/route-a", { a: "hello", b: "world" });
        assert.equal(window.location.hash, "#/route-a?a=hello&b=world");
    });
});
