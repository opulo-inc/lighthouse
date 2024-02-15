/*
 * Copyright (c) 2023 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

function $(selector) {
    return document.querySelector(selector);
}

function $$(selector) {
    return document.querySelectorAll(selector);
}

function $make(tag_name, properties = {}) {
    const elem = document.createElement(tag_name);
    for (const [name, value] of Object.entries(properties)) {
        if (name === "children") {
            for (const child of value) {
                elem.appendChild(child);
            }
        } else if (name === "innerText") {
            elem.innerText = value;
        } else if (name === "innerHTML") {
            elem.innerHTML = value;
        } else {
            elem.setAttribute(name, value);
        }
    }
    return elem;
}

const ui = {
    connect: $("#connect"),
    output: $("#output"),
};

let socket;

function main() {
    socket = new WebSocket(relativeWebSocketURL("/websocket"));
    socket.onopen = (event) => {
        socket.send(
            JSON.stringify({ jsonrpc: "2.0", method: "hello", id: 42 })
        );
    };
    socket.onmessage = (event) => {
        console.log(event.data);
        // socket.send("hello, back!");
    };
}

main();

function relativeWebSocketURL(path) {
    return (
        (window.location.protocol === "https:" ? "wss://" : "ws://") +
        window.location.host +
        path
    );
}
