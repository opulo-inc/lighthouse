/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, customElement, nothing } from "@glimmer/base/lit";
import { click } from "@glimmer/base/testing/mouse";
import { assert, fixture, html, oneEvent } from "@open-wc/testing";
import { AnchorProxyController, IsAnchorLike } from "./anchor";

@customElement("test-anchor")
class TestAnchorLike extends IsAnchorLike(LitElement) {
    protected override render(): unknown {
        return html`${this.renderAnchor()}`;
    }
}

suite("lit.IsAnchorLike", function () {
    setup(function () {
        window.location.hash = "";
    });

    test("defaults", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor>example</test-anchor>`);

        // Check default values
        assert.equal(el.disabled, false);
        assert.equal(el.href, undefined);
        assert.equal(el.rel, undefined);
        assert.equal(el.target, undefined);
        assert.equal(el.download, undefined);
        assert.equal(el.referrerPolicy, undefined);

        assert.isFalse(el.hasAttribute("disabled"));
        assert.isFalse(el.hasAttribute("href"));
        assert.isFalse(el.hasAttribute("rel"));
        assert.isFalse(el.hasAttribute("target"));
        assert.isFalse(el.hasAttribute("download"));
        assert.isFalse(el.hasAttribute("referrerpolicy"));
    });
    test("attributes", async function () {
        const el = await fixture<TestAnchorLike>(
            html`<test-anchor
                disabled
                href="#href"
                rel="noopener"
                target="_blank"
                download="example.txt"
                referrerpolicy="no-referrer"
                >example</test-anchor
            >`,
        );
        await el.updateComplete;

        assert.equal(el.disabled, true);
        assert.equal(el.href, "#href");
        assert.equal(el.rel, "noopener");
        assert.equal(el.target, "_blank");
        assert.equal(el.download, "example.txt");
        assert.equal(el.referrerPolicy, "no-referrer");

        assert.isTrue(el.hasAttribute("disabled"));
        assert.equal(el.getAttribute("href"), "#href");
        assert.equal(el.getAttribute("rel"), "noopener");
        assert.equal(el.getAttribute("target"), "_blank");
        assert.equal(el.getAttribute("download"), "example.txt");
        assert.equal(el.getAttribute("referrerpolicy"), "no-referrer");

        assert.isNotNull(el.anchor);
        assert.equal(el.anchor?.hash, "#href");
        assert.equal(el.anchor?.rel, "noopener");
        assert.equal(el.anchor?.target, "_blank");
        assert.equal(el.anchor?.download, "example.txt");
        assert.equal(el.anchor?.referrerPolicy, "no-referrer");
    });
    test("click()", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor href="#href">example</test-anchor>`);
        const clicked = oneEvent(document, "click", false);

        await click(el);
        await clicked;

        assert.equal(window.location.hash, "#href");
    });
    test("click() when [disabled]", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor href="#href" disabled>example</test-anchor>`);
        await click(el);

        assert.notEqual(window.location.hash, "#href");
    });
});

@customElement("test-proxy-anchor")
class TestProxyAnchor extends IsAnchorLike(LitElement) {
    _ = new AnchorProxyController(this);

    protected override render(): unknown {
        return html`${this.renderAnchor({ hidden: true, anchorContent: nothing })}
            <p>target</p>`;
    }
}

suite("lit.AnchorProxyController", function () {
    test("click()", async function () {
        const el = await fixture<TestProxyAnchor>(html`<test-proxy-anchor href="#href"></test-proxy-anchor>`);
        const clicked = oneEvent(document, "click", false);

        await click(el);
        await clicked;

        // The click should proxy to the anchor, causing the page to navigate
        assert.equal(window.location.hash, "#href");
    });
});
