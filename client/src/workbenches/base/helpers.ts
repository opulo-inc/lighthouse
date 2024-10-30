/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { unflatten } from "@glimmer/common/object";
import { confirm } from "@glimmer/elements";

// TODO: Move this somewhere else
/**
 * Gets the data from the given <form> and turns it into a Record while unflattening
 * all the keys.
 */
export function getFormData(form: HTMLFormElement): Record<string, FormDataEntryValue> {
    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries()) as Record<string, FormDataEntryValue>;
    return unflatten(data);
}

export async function confirmUnsavedChanges() {
    return await confirm(`Unsaved changes will be discarded, are you sure?`, {
        confirmText: "I'm sure",
        confirmVariant: "danger",
    });
}

export async function confirmDelete(itemName: string = "this item") {
    return await confirm(`Are you sure you want to delete ${itemName}?`, {
        confirmText: "Delete",
        confirmVariant: "danger",
    });
}
