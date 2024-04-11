/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Creates a websocket URL using the current Window's URL.
 *
 * For example, if the Window is at http://machine.local, calling
 * relativeWebSocketURL("/ws") would return "ws://machine.local/ws".
 */
export function relativeWebSocketURL(path: string): string {
    return (
        (window.location.protocol === "https:" ? "wss://" : "ws://") +
        window.location.host +
        path
    );
}
