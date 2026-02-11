/*
 * Copyright (c) 2024 Opulo, Inc
 * Published under the Mozilla Public License
 * Full text available at: https://www.mozilla.org/en-US/MPL/
 */

/**
 * Yrsa is a tiny, barebones, reactive state manager in the style of [Zustand] and, to some extent, [Redux].
 *
 * Yrsa is intended to work as-is for Glimmer's use cases, but also designed to be similar enough to Zustand to be
 * replaced by it should we find that Yrsa is not sufficient. Both Yrsa and Zustand are strikingly minimalist, so both
 * represent minimal risk of technical debt.
 *
 * Like Zustand and Redux, Yrsa is built around the idea of immutable state. State is modeled as plain data and a set
 * of actions to generate the next state.
 *
 * Yrsa breaks from both Redux and Zustand in a few key ways:
 * - Yrsa does not depend on React or React's render methodology in any way. Yrsa has [Lit] integration to support
 *   Glimmer's use case.
 * - Yrsa has selectors, but defaults to shallow equality. You also don't have to use selectors to use a store.
 * - Like Zustand but unlike Redux, Yrsa does not require the use of Reducers or seperating action requests and action
 *   execution. Actions are just regular functions, and the reducer pattern can be implemented on
 *   top of that if needed.
 * - Yrsa does not care nor strongly suggest a single, global store. Smaller, idependent stores are totally fine and
 *   encouraged in some cases. Like Zustand and unlike Redux, slices are opt-in and follow normal functional composition
 *   patterns.
 * - Yrsa does not do TypeScript golf to afford strongly-typed middleware like Zustand. Yrsa's initial implementation
 *   doesn't have middleware, but it's possible to write a similar middleware/enhancers pattern.
 *
 * P.S.: Yrsa comes from old Norse for "she bear", as Zustand comes from Germanic "bear".
 *
 * References and further reading:
 * - *Redux Style Guide*. Redux authors.
 *   Note: While Yrsa differs from Redux in several ways, Redux's style guide remains the foremost resource on
 *   understanding and using reactive stores.
 *   URL: https://redux.js.org/style-guide/
 * - *Stores: Making State Global Without React's Context API*. Max Yinger.
 *   Note: Shows building a Zustand-like state manager from scratch.
 *   URL: https://commerce.nearform.com/blog/2021/stores-no-context-api
 * - *Steps to Develop Global State for React With Hooks Without Context*. Daishi Kato.
 *   Note: Show a minimalist state manager, written by one of the maintainers of Zustand.
 *   URL: https://blog.axlight.com/posts/steps-to-develop-global-state-for-react/
 * - *Working with Zustand*. TKDodo.
 *   Note: Shows some practical guidance on using Zustand.
 *   URL: https://tkdodo.eu/blog/working-with-zustand
 * - *Files app state management*. Chromium authors.
 *   Note: A Redux-like state management system well integrated into a Lit codebase, with many practical examples.
 *   URL: https://source.chromium.org/chromium/chromium/src/+/main:ui/file_manager/file_manager/state/README.md
 *
 * [Zustand]: https://docs.pmnd.rs/zustand/getting-started/introduction
 * [Redux]: https://redux.js.org/
 * [Lit]: https://lit.dev
 */

export { combine } from "./combine";
export { computed } from "./computed";
export { SelectorController, useSelector, useStore, watch } from "./lit";
export { shallowEqual } from "./shallow-equal";
export {
    create,
    select,
    type EqualityFn,
    type ISelector,
    type IStore,
    type Listener,
    type SelectFn,
    type StateCreator,
    type Unsubscribe,
} from "./store";
