/**
 * This is a handwritten file from lib/, copied as-is. Do not modify.
 */
export type Ok<V = unknown> = {
    value: V;
};

export type Err<E = unknown> = {
    error: E;
};

/* Note: this is intentionally done as a non-union type to to allow traversal using the "value" and "error" keys */
export type Result<V = unknown, E = unknown> = {
    value?: V | null;
    error?: E | null;
};
