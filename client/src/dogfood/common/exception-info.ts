/*
 * Copyright (c) 2025 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

export type ExceptionInfo = {
    type: string;
    string: string;
    repr: string;
    module: string;
    notes?: string[] | null;
    stack?: {
        frames: {
            filename: string;
            is_hidden: boolean;
            line?: string;
            lineno: number | null;
            module_name: string;
            qualname: string;
            name: string;
        }[];
    } | null;
    cause?: ExceptionInfo | null;
    context?: ExceptionInfo | null;
    exceptions?: ExceptionInfo[] | null;
};

export const emptyExceptionInfo = (): ExceptionInfo => ({
    type: "",
    string: "",
    repr: "",
    module: "",
});
