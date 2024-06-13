/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import sinon from "sinon";

export function eventSpy(el: HTMLElement, event: string, preventDefault: boolean = false) {
    const spy = sinon.spy();
    el.addEventListener(event, (e) => {
        if (preventDefault) {
            e.preventDefault();
        }
        spy(e);
    });
    return spy;
}
