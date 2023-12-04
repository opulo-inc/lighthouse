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
    inputImgCntr: $("#input-image-container"),
    inputImg: $make("img", {
        src: `/static/1.jpg`,
    }),
    sourceSelectors: $$(".source-selector button"),
    outputImgCntr: $("#output-image-container"),
    outputImg: $make("img", {
        src: `/static/2.jpg`,
    }),
    scriptOutput: $("#script-output"),
};

ui.inputImgCntr.appendChild(ui.inputImg);
ui.outputImgCntr.appendChild(ui.outputImg);

async function selectSourceAndRunScript(source) {
    let req = await fetch("/select-source", {
        method: "POST",
        body: JSON.stringify({ source: source }),
    });
    let resp = await req.json();

    ui.inputImg.src = resp["preview_url"].replace("0.0.0.0", document.location.hostname);
    ui.outputImg.src = `http://${document.location.hostname}:8081/`;

    req = await fetch("/run-script", {
        method: "POST",
        body: JSON.stringify({ script: resp["script"] }),
    });
    resp = await req.json();

    ui.scriptOutput.innerText = resp["output"];
}

selectSourceAndRunScript("bottom");

for (const btn of ui.sourceSelectors) {
    btn.addEventListener("click", async () => {
        selectSourceAndRunScript(btn.name);
    });
}
