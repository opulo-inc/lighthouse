import type { RequestParams } from "@glimmer/common/jsonrpc";
import { create, type IStore } from "@glimmer/common/yrsa/store";
import { connectionCall, subscribeOnConnect } from "@glimmer/stores/connection";

export type Call = <T>(method: string, params?: RequestParams) => PromiseLike<T>;

/**
 * A helper to create an Yrsa store that syncs a resource on the host via RPC.
 */
export const createHostStore = <T extends object>(name: string, initial: T): { store: IStore<T>; call: Call } => {
    const call = async <T>(method: string, params?: RequestParams) => {
        return await connectionCall<T>(`${name}.${method}`, params);
    };

    const store = create<T>(({ get, set }) => {
        subscribeToStateChanges<T>(name, set, () => call("get"));
        return initial;
    });

    return { store, call };
};

const subscribeToStateChanges = <T>(
    name: string,
    onEvent: (value: T) => void,
    getInitial: (() => Promise<T>) | null,
) => {
    return subscribeOnConnect<[T]>(
        name,
        ([value]) => {
            onEvent(value);
        },
        async () => {
            if (getInitial == null) {
                return;
            }
            onEvent(await getInitial());
        },
    );
};
