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
    for(const e of elements) {
        e.removeAttribute(attribute);
    }
}

const ui = {
    streamCntr: $("#stream-container"),
    streams: $$("#stream-container .image-container"),
    inputImgCntr: $("#input-image-container"),
    inputImg: $make("img", {
        src: `/images/1.jpg`,
    }),
    outputImgCntr: $("#output-image-container"),
    outputImg: $make("img", {
        src: `/images/2.jpg`,
    }),
    streamSelectors: $$(".stream-selector button"),
    sourceSelectors: $$(".source-selector button"),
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

    const script = source == "test" ? "bottom.py" : `${source}.py`

    req = await fetch("/run-script", {
        method: "POST",
        body: JSON.stringify({ script: script }),
    });
    resp = await req.json();

    ui.scriptOutput.innerText = resp["output"];
}

let currentSource = "";

for (const btn of ui.sourceSelectors) {
    btn.addEventListener("click", async () => {
        $removeAttribute(ui.sourceSelectors, "selected");
        btn.setAttribute("selected", "");
        currentSource = btn.name;
        await selectSourceAndRunScript(btn.name);
    });
}

for (const btn of ui.streamSelectors) {
    btn.addEventListener("click", async () => {
        $removeAttribute(ui.streamSelectors, "selected");
        btn.setAttribute("selected", "");

        for(const stream of ui.streams) {
            if(stream.getAttribute("name") == btn.name) {
                stream.removeAttribute("hidden");
            } else {
                stream.setAttribute("hidden", "");
            }
        }

        // When switching from live to vision, ask the host to capture a new
        // frame and run vision on it.
        if(btn.name == "vision") {
            await selectSourceAndRunScript(currentSource);
        }
    });
}

ui.sourceSelectors[0].click();
ui.streamSelectors[1].click();
