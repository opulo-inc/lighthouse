/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { resetMouse, sendMouse } from "@web/test-runner-commands";

/**
 * Testing helper to simulate clicking on the given element.
 *
 * This differs from calling `element.click()` or `element.dispatchEvent(new Event("click"))`
 * as it actually instructs the browser to click on the element as if a user did it.
 */
export async function click(element: HTMLElement) {
    const position = getElementCenter(element);
    await sendMouse({ type: "move", position: position });
    await sendMouse({ type: "click", position: position, button: "left" });
    await resetMouse();
}

function getElementCenter(element: HTMLElement): [number, number] {
    const { x, y, width, height } = element.getBoundingClientRect();

    return [Math.floor(x + window.scrollX + width / 2), Math.floor(y + window.scrollY + height / 2)];
}
