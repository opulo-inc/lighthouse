export type Ok<V = unknown> = {
    value: V;
};

export type Err<E = unknown> = {
    error: E;
};

export type Result<V = unknown, E = unknown> = Ok<V> | Err<E>;
