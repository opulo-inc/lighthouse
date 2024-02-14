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

function $removeAttribute(elements, attribute) {
    for (const e of elements) {
        e.removeAttribute(attribute);
    }
}

const ui = {
    connect: $("#connect"),
    output: $("#output"),
};
