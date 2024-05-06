/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { LitElement, customElement } from "@glimmer/base/lit";
import { click } from "@glimmer/base/testing/mouse";
import { assert, fixture, html, oneEvent } from "@open-wc/testing";
import { IsAnchorLike } from "./anchor";

@customElement("test-anchor")
class TestAnchorLike extends IsAnchorLike(LitElement) {
    protected override render(): unknown {
        return "test-anchor";
    }
}

suite("lit.IsAnchorLike", function () {
    setup(function () {
        window.location.hash = "";
    });

    test("defaults", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor></test-anchor>`);

        // Check default values
        assert.equal(el.disabled, false);
        assert.isFalse(el.hasAttribute("disabled"));
        assert.equal(el.href, "");
        assert.equal(el.getAttribute("href"), "");
        assert.equal(el.rel, "");
        assert.equal(el.getAttribute("rel"), "");
        assert.equal(el.target, "");
        assert.equal(el.getAttribute("target"), "");
        assert.equal(el.download, undefined);
        assert.isFalse(el.hasAttribute("download"));
        assert.equal(el.referrerPolicy, "");
        assert.equal(el.getAttribute("referrerpolicy"), "");

        // No href means no proxy anchor, and no auto-assigned role
        assert.isNull(el.anchor);
        assert.isFalse(!!el.role);
    });
    test("attributes", async function () {
        const el = await fixture<TestAnchorLike>(
            html`<test-anchor
                disabled
                href="#href"
                rel="noopener"
                target="_blank"
                download="example.txt"
                referrerpolicy="no-referrer"></test-anchor>`,
        );

        assert.equal(el.role, "link");
        assert.equal(el.disabled, true);
        assert.isTrue(el.hasAttribute("disabled"));
        assert.equal(el.href, "#href");
        assert.isTrue(el.anchor?.href.endsWith("#href"));
        assert.equal(el.getAttribute("href"), "#href");
        assert.equal(el.rel, "noopener");
        assert.equal(el.getAttribute("rel"), "noopener");
        assert.equal(el.anchor?.rel, "noopener");
        assert.equal(el.target, "_blank");
        assert.equal(el.getAttribute("target"), "_blank");
        assert.equal(el.anchor?.target, "_blank");
        assert.equal(el.download, "example.txt");
        assert.equal(el.getAttribute("download"), "example.txt");
        assert.equal(el.anchor?.download, "example.txt");
        assert.equal(el.referrerPolicy, "no-referrer");
        assert.equal(el.getAttribute("referrerpolicy"), "no-referrer");
        assert.equal(el.anchor?.referrerPolicy, "no-referrer");
    });
    test("click()", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor href="#href"></test-anchor>`);
        const clicked = oneEvent(document, "click", false);

        await click(el);
        await clicked;

        assert.equal(window.location.hash, "#href");
    });
    test("click() when [disabled]", async function () {
        const el = await fixture<TestAnchorLike>(html`<test-anchor href="#href" disabled></test-anchor>`);
        await click(el);

        assert.notEqual(window.location.hash, "#href");
    });
});
