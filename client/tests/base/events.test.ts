/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { Events, type GenericCustomEventMap } from "../../src/base/events";

suite("base.events", function () {
    test("dispose", function () {
        const events = new Events<GenericCustomEventMap>();
        let count = 0;

        const listener = events.on("thing", () => count++);

        assert.equal(count, 0);

        events.emit("thing");
        assert.equal(count, 1);

        /* Disposing should remove the listener, so count shouldn't increase */
        listener.dispose();
        events.emit("thing");
        assert.equal(count, 1);
    });

    test("on/off", function () {
        const events = new Events<GenericCustomEventMap>();
        let count = 0;
        const callback = () => count++;

        events.on("thing", callback);

        assert.equal(count, 0);

        events.emit("thing");
        assert.equal(count, 1);

        /* Off should remove the listener, count should remain 1 */
        events.off("thing", callback);
        events.emit("thing");
        assert.equal(count, 1);
    });

    test("once", async function () {
        const events = new Events<GenericCustomEventMap>();
        let count = 0;

        const p = events.once("thing", () => count++);

        assert.equal(count, 0);

        events.emit("thing");
        assert.equal(count, 1);

        /* Once should dispose the listener after the first call, so count shouldn't increase */
        events.emit("thing");
        assert.equal(count, 1);

        /* The promise should be resolved with the event */
        assert.instanceOf(await p, CustomEvent);
    });

    test("typed", async function () {
        class ThingEvent extends CustomEvent<string> {
            constructor(detail: string) {
                super("thing", { detail: detail });
            }
        }

        interface MyEventMap {
            thing: ThingEvent;
        }

        const events = new Events<MyEventMap>();

        const p = events.once("thing", (event: ThingEvent) => {});

        events.emit(new ThingEvent("hello"));

        const e = await p;
        assert.instanceOf(e, ThingEvent);
        assert.equal(e.detail, "hello");
    });

    test("custom events", async function () {
        const events = new Events<GenericCustomEventMap>();

        const p = events.once("thing");

        events.emit("thing", { detail: "meep" });

        assert.equal((await p).detail, "meep");
    });
});
