/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export function $(selector) {
    return document.querySelector(selector);
}

export function $$(selector) {
    return document.querySelectorAll(selector);
}

export function $make(tag_name, properties = {}) {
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

export function $log(...args) {
    const dst = $("#output");
    console.log(...args);
    let text =
        args
            .map((v) => {
                if (typeof v === "string") {
                    return v;
                } else {
                    return `<${v.constructor.name} ${JSON.stringify(v)}>`;
                }
            })
            .join(" ") + "\n";
    dst.innerText += text;
}

export function relativeWebSocketURL(path) {
    return (
        (window.location.protocol === "https:" ? "wss://" : "ws://") +
        window.location.host +
        path
    );
}
