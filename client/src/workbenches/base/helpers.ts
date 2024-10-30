/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

import { confirm } from "@glimmer/elements";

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
