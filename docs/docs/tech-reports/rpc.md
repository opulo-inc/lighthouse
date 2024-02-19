# Machine control technical report

> @theacodes, Feb 19th, 2024

This technical report covers activities related to the *Remote Procedure Call (RPC)* vignette. This vignette focuses on communication between the Browser-based client and the Python host.

[TOC]

## Report summary

Glimmer's `./vignettes/src/vignettes/rpc` contains a working proof of concept that demonstrates RPC communication between the client and server. This can be run using:

```shell
cd ./vignettes
hatch run rpc
```

## Details

`main.py` has a simple `RPCService` whose methods can be called from the client. These methods can take positional or named arguments and can return basic types such as `int`, `str`, `bool`, `list`, and `dict`.

```python
async def greet(self, name: str, place: str):
    return f"Hello {name} from {place}!"
```

The client can call this method using:

```javascript
greeting = await rpcConnection.call("greet", ["Thea", "Georgia"]);
```

Glimmer exposes these methods using [JSON-RPC] over [WebSockets]. These are exceeding common technologies which gives us a wide variety of existing resources and references. The quick gist is that a typical request/response looks like this:

```json
// Request
{"id": 42, "method": "greet", "params": ["Thea", "Georgia"]}
// Response
{"id": 42, "result": "Hello Thea from Georgia!"}
```

## Host

On the host side, `HostApp` is a standard `aiohttp` web application that hands websocket connections over to Glimmer's high-level `WebSocketConnection` class. `WebSocketConnection` is a slightly nicer wrapper over `aiohttp`'s raw WebSockets interface, critically providing a *send queue*, allowing host code to queue messages to be relayed to the client without blocking or needing to directly deal with the WebSocket's IO. This takes a lot of cues from [HomeAssistant's WebSockets implementation][hass-websockets].

`WebSocketConnection` relays incoming messages to a *handler*, in this case, `JSONRPCWebSocketHandler`. This class is super simple and really just hands the message off to a `Dispatcher`. This `Dispatcher` is analogous to a *router* in a typical web application, it routes requests to specific methods based on their names. Once the request has been handed off to the right method, the response flows in the opposite direction: from method to `Dispatcher` to `JSONRPCWebSocketHandler` to `WebSocketConnection`'s send queue and eventually, to the client.

```mermaid
sequenceDiagram
  autonumber
  participant client as Client
  participant connection as WebSocketConnection
  participant handler as JSONRPCWebSocketHandler
  participant dispatcher as Dispatcher
  participant app as App/service
  client->>+connection: call greet(...) pls
  connection->>+handler: handle message
  handler->>+dispatcher: find and call greet
  dispatcher->>+app: greet(...)
  app-->>-dispatcher: "Hello!"
  dispatcher-->>-handler: prepare response
  handler-->>-connection: queue response message
  connection-->>-client: response message
```

## Async

As with all of Glimmer's other code in the "web" umbrella, the RPC code uses [asyncio] and the methods exposed to the client are `async`. This does not, however, force `asyncio` throughout the host application. The RPC methods are intended to be *very* lightweight wrappers over more sophisticated code within the host. For interacting with blocking operations that don't have an special considerations on order of execution or thread affinity, RPC methods can use [asyncio.to_thread]. For interacting with more complex machinery, the [machine control](./machine-control.md) vignette provides an answer: it uses a `Promise`-based implementation to handle asynchronous communication with the machine, which must be executed in order and on a single thread. `Promise` can be chained to an `asyncio.Future` to allow async code to call deferred methods basically transparently:

```python
async def firmware_info(self):
    return await self.machine.get_firmware_info.promise()
```

## Client

The client requires considerably less ceremony since WebSockets is built into the Web Platform. The client code therefore really only needs to deal with JSON-RPC, which is implemented by `jsonrpc.js`. The only special bit of client code is that it keeps track of outgoing request IDs so it can match it with the corresponding response when it arrives.

```javascript
// positional arguments
greeting = await rpcConnection.call("greet", ["Thea", "Georgia"]);
// named arguments
greeting = await rpcConnection.call("greet", {name: "Thea", location: "Georgia"});
```

## Follow ups

This is a super barebones implementation of JSON-RPC over WebSockets. There's still plenty of things that should be considered for a production-ready implementation:

* There's very little validation of requests or responses. Passing an invalid number of positional arguments or a named argument that doesn't exist will return an error, but there's nothing stopping you from passing the wrong *type* for a parameter, which might lead to unexpected errors within the host. Likewise, while responses are limited to types that `json.dumps` can encode, there's nothing stopping you from doing things like returning a string when the client expects an integer. Glimmer is already using [pydantic], so it's possible we could do some of this validation automatically from type annotations. Heavier-weight frameworks use an [IDL] and code generation to handle this, but that's likely overkill for us.
* Similar to the above, the client doesn't have any *static* knowledge of the host's RPC methods, parameters, and response types. It's possible to write client code that invokes an RPC method that doesn't exist, or passes the wrong arguments, or makes incorrect assumptions about the response. We can possibly address this with some basic code generation using [pydantic's JSON schema integration][pydantic-json-schema].
* This proof of concept doesn't include any server sent *notifications*, but all of the groundwork is in place.
* Registering RPC methods with `Dispatcher` is tedious, though it's likely easy enough for us to make a decorator or other metaprogramming magic to handle that automatically.
* The client is pretty rudimentary and doesn't handle things like keep alive, heartbeats, temporary disconnections and automatically reconnecting.

It's important to note that the RPC implementation here doesn't need to solve the same set of problems as a general purpose, public-facing RPC implementation like [gRPC] or [Thrift]. Since this a special purpose host with a *single* client implementation that's distributed with the host, we don't necessarily need things like versioned APIs, authentication, rigidly defined services, methods, and messages, and so on.

Some useful other projects to look at:

* [trpc](https://trpc.io/)
* [wslink](https://github.com/Kitware/wslink/blob/master/design.md)
* [ws-aiohttp](https://github.com/wsrpc/wsrpc-aiohttp?tab=readme-ov-file)
* [wamp](https://wamp-proto.org/)
* [rpc-websockets](https://github.com/elpheria/rpc-websockets/tree/trunk)
* [Discord's gateway](https://discord.com/developers/docs/topics/gateway#connections)

[JSON-RPC]: https://www.jsonrpc.org/specification
[WebSockets]: https://developer.mozilla.org/en-US/docs/Web/API/WebSocket
[hass-websockets]: https://github.com/home-assistant/core/blob/b3452dc3f3c41d9efee3c3cc63f6981fc5da3f5d/homeassistant/components/websocket_api/http.py
[asyncio]: https://docs.python.org/3/library/asyncio.html
[asyncio.to_thread]: https://docs.python.org/3/library/asyncio-task.html#running-in-threads
[gRPC]: https://en.wikipedia.org/wiki/gRPC
[Thrift]: https://en.wikipedia.org/wiki/Apache_Thrift
[pydantic]: https://docs.pydantic.dev/latest/
[IDL]: https://en.wikipedia.org/wiki/Interface_description_language
[pydantic-json-schema]: https://docs.pydantic.dev/latest/concepts/json_schema/
