/**
 * This is a handwritten file from lib/, copied as-is. Do not modify.
 */
export type Ok<V = unknown> = {
    value: V;
};

export type Err<E = unknown> = {
    error: E;
};

export type Result<V = unknown, E = unknown> = Ok<V> | Err<E>;
