# Debug app technical report

> @theacodes, Feb 29th, 2024

This technical report covers activities related to the *Stateful Application Skeleton* vignette, specifically implementing a smaller-scale application that encompasses the major technical functionality needed for Glimmer using the solutions presented by the previous vignettes:

1. Thread management
2. Client/host RPC communication
3. Machine communication
4. Deferred execution

This is accomplished by re-creating [debug.opulo.io](https://debug.opulo.io) using Glimmer. This provides a relatively simplified interface for checking, testing, and troubleshooting a Lumen.

[TOC]

## Report summary

Glimmer's `./vignettes/src/vignettes/debug_app` contains a working re-creation of [debug.opulo.io]. This can be run using:

```shell
cd ./vignettes
hatch run debug_app
```

This runs the *host* application which serves up a client and RPC interface for communicating with the machine.

```mermaid
sequenceDiagram
  participant client as Client
  participant host as Host
  participant machine as Machine
  client-->host: RPC over WebSocket
  host-->machine: G-Code over Serial

```

## Details

`main.py` mostly resembles a combination of the previous [machine control](./machine-control.md) and [rpc](./rpc.md) vignettes. It introduces a top-level, stateful "God" object called `Glimmer` that oversees the various parts of the host:

1. It creates a `MachineManager` to manage the connection to the machine.
1. It creates a `jsonrpc.Dispatcher` for routing and dispatching RPC methods.
1. It creates a `GlimmerRPCService`, `MachineRPCService`, and `PhotonRPCServer` to expose RPC methods. These are the method the client can use to interact with both Glimmer itself and the machine.
1. It creates a `GlimmerWebApp` that handles serving up the static files for the client and passes along the `jsonrpc.Dispatcher` so WebSocket connections from the client can call RPC methods.
1. It starts the threads for the `MachineManager` and the `GlimmerWebApp`.

Once it's started up, you can open up http://localhost:8080/ to use the client. The first thing you'll want to do is connect to the machine by putting in a serial port path and clicking `Connect`. Then you can use the other controls to interact with the machine.

## Follow ups

While this vignette does a good job of demonstrating a very basic application structure for Glimmer, there's of course still other major chunks of functionality that will appear in the full application, including:

1. Data persistence
2. Logging
3. Robust error handling
4. Configuration

Thankfully, these things are well understood with a variety of solutions at our disposal. It's likely that while we may start with a more simplistic approach to these things, we'll ultimately need to iterate as the scope and functionality grows.

Glimmer will also need to incorporate [camera capture](./camera-capture.md), [camera control](./camera-control.md), [video streaming](./video-streaming.md), and [machine vision](./machine-vision.md). Thankfully we've thoroughly explored these and have working proof of concept code for all them. While it would've been possible to integrate those into this demonstration application, I feel that it would've added more noise than clarity.
