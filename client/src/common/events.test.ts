/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { assert } from "chai";
import { DeferredEmitter, Emitter, Event } from "./events";

suite("events", function () {
    test("Emitter", function () {
        const emitter = new Emitter<void>();
        const event = emitter.event;
        let count = 0;
        const callback = () => count++;

        const listener = event(callback);

        assert.equal(count, 0);

        emitter.fire();
        assert.equal(count, 1);

        /* Dispose should remove the listener, count should remain 1 */
        listener.dispose();
        emitter.fire();
        assert.equal(count, 1);
    });

    test("Event.promise()", async function () {
        const emitter = new Emitter<string>();
        const p = Event.promise(emitter.event);

        emitter.fire("meep");

        assert.equal(await p, "meep");

        assert.isFalse(emitter.hasListeners);
    });

    test("DeferredEmitter", function (done) {
        const emitter = new DeferredEmitter<void>();
        let count = 0;

        emitter.event(() => {
            count++;
        });

        emitter.fire();
        assert.equal(count, 0);
        emitter.fire();
        assert.equal(count, 0);

        // Should wait until the event loop is done first.
        setTimeout(() => {
            assert.equal(count, 2);
            done();
        }, 0);
    });
});
