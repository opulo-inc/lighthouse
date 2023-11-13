/*
 * Copyright (c) 2023 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

const form = document.querySelector("form");

function build_form(controls) {
    for(const control of controls) {
        const field = document.createElement("div");

        const label = document.createElement("label");
        label.innerHTML = `<span>${control.description}</span><span>Default: ${control.default}</span>`;
        field.append(label);

        if(control.type == "number") {
            const input = document.createElement("input");
            input.name = control.name;
            input.type = "range";
            input.min = control.min;
            input.max = control.max;
            input.step = control.step;
            input.value = control.value;
            input.disabled = !control.writeable;
            field.append(input);

            const output = document.createElement("output");
            output.value = input.value;
            field.append(output);
            input.addEventListener("input", () => {
                output.value = input.value;
            });
        }

        if(control.type == "bool") {
            const hidden_input = document.createElement("input");
            hidden_input.name = control.name;
            hidden_input.type = "hidden";
            hidden_input.value = "0";
            field.append(hidden_input);

            const input = document.createElement("input");
            input.name = control.name;
            input.type = "checkbox";
            input.checked = control.value;
            input.value = "1";
            field.append(input);
        }

        if(control.type == "menu") {
            const input = document.createElement("select");
            input.name = control.name;

            for(const [key, value] of Object.entries(control.options)) {
                const option = document.createElement("option");
                option.value = key;
                option.innerText = value;
                option.selected = control.value == key;
                input.append(option);
            }
            field.append(input);
        }

        form.append(field);
    }

    form.addEventListener("change", () => {
        form_change();
    });
}

function update_form(controls) {
    for(const control of controls) {
        if(control.type == "bool") {
            const input = document.querySelector(`input[name=${control.name}][type=checkbox]`);
            input.checked = control.value;
        } else {
            const input = document.querySelector(`[name=${control.name}]`);

            if(!input) {
                continue;
            }

            if(input.value != control.value) {
                input.value = control.value;
            }

            input.disabled = !control.writeable;
        }
    }
}

async function form_change() {
    const form_data = Object.fromEntries(new FormData(form));
    console.log(form_data);

    const resp = await (await fetch("/controls", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(form_data),
    })).json();

    update_form(resp);
}

async function main() {
    const resp = await (await fetch("/controls")).json();
    console.log(resp);
    build_form(resp);
}

main();
