# Machine control technical report

> @theacodes, Feb 18th, 2024

This technical report covers activities related to the *machine control* vignette. This vignette focuses on communicating with the Lumen motherboard with G-code over USB serial.

[TOC]

## Report summary

Glimmer's `./vignettes/src/vignettes/control` contains a working proof of concept that demonstrates communication with the Lumen motherboard. This can be run using:

```shell
cd ./vignettes
hatch run machine-control /dev/ttyACM0
```

Additionally, there's a mock virtual motherboard useful for testing without the live machine:

```shell
cd ./vignettes
hatch run machine-control-mock-mobo
```

## Details

Looking at `main.py` shows a deceptively simple high-level interface to working with the machine:

```python
mm = MachineManager()
mm.start()
mm.connect(serial_port_name=args[0]).result()
print(mm.machine.get_firmware_info())
```

Beneath this lies a fair amount of code that handles:

- Opening and managing communication with the serial port.
- Tracking G-code commands and responses.
- Running all machine communication in a separate thread.

Each of these responsibilities presents interesting challenges and implementation strategies.

## Serial port

`serialio.py` encapsulates the fundamental parts of serial port communication, notably, `SerialTextIOWrapper` handles encoding writes and decoding reads from the port in a way that doesn't introduce unnecessary delays. In my experiments, tying to use Python's built-in `TextIOWrapper` introduced odd line buffering.

## G-code session

The Lumen motherboard runs [Marlin], which speaks its own flavor of [G-code]. While G-code is fairly easy to understand and work with, it's a *one way* specification, as such, there really isn't any standardization on how controllers should receive and respond to G-code over a serial port. Most firmware [follows RepRap] by replying with `ok\n` when a command is received. However, since almost all firmwares [buffer] commands, this does not mean the requested action has actually been completed. There's also different replies when a "read" command is issued, such as a command to report the current machine position.

All this is to say that communicating with with a G-code controller isn't as straightforward as one would hope, even if you're just streaming a G-code file from a host computer. This has lead to "G-Code Senders" like [UGS], and it's this sort of strategy we have to take for Glimmer.

Glimmer's G-code sender takes many cues from [OctoPrint's comms.py], which in turn originated from [Cura]. Glimmer's `GCodeSession` class provides a simplified request/response interface. It manages sending a request and collecting any incoming lines from the controller. The collected lines between the sent request and the acknowledgment `ok` are returned as the response.

```python
session = GCodeSession(port)
position = session.send("M115")
print(position)
```

`GCodeSession` works well for our proof of concept, but will need some additional work to be resilient enough for production. The two major things that will need to be addressed are sideband information and concurrently reading.

Sideband information is additional information sent by Marlin that isn't necessarily part of the response. For example, if Marlin is busy doing something, it will periodically sent a `busy:processing\n` message. Right now Glimmer only handles these busy messages, but there's other ones that need to be handled as well such as `fatal:` and `error:`.

Concurrently reading refers to the fact that Glimmer's current GCodeSession doesn't continuously `read()` from the serial port. It only calls `read()` after sending a request and stops once it receives an `ok` and doesn't `read()` again until the next request. While this works okay for our proof of concept, it unfortunately means that errors and other sideband information do not appear until the next request is made. OctoPrint solves this by reading from the port in a separate thread, and we could take a similar approach.

[Marlin]: https://marlinfw.org/
[G-code]: https://en.wikipedia.org/wiki/G-code
[follows RepRap]: https://reprap.org/wiki/G-code#Replies_from_the_RepRap_machine_to_the_host_computer
[buffer]: https://reprap.org/wiki/G-code#Buffering
[UGS]: https://winder.github.io/ugs_website/
[OctoPrint's comms.py]: https://github.com/OctoPrint/OctoPrint/blob/65a5533c5d645f7033f01056c8ef735a938339f0/src/octoprint/util/comm.py
[Cura]: https://github.com/daid/Cura

## Machine thread

The final piece of this vignette is handling all machine operations communication in a separate thread. Machine operations are all carried out via the `Machine` class that presents a simple, synchronous, blocking interface. Glimmer needs to be able to do other stuff while the machine is completing operations, so the actual execution of this stuff happens in another thread.

While not an enormous concept in theory, in practice, this can get tricky. As noted in the [machine vision](../tech-reports/machine-vision.md) tech report, coordinating operations between multiple threads and working with Python's [asyncio] can be pretty daunting. I wanted to try a simpler approach here using only threads, especially since `pyserial` doesn't support asyncio. I think the result is much easier to work with than where we ended up with the machine vision vignette.

The way this all works is that the `Machine` class and friends can be written like standard, synchronous, blocking code:

```python
def enable_vacuum(self):
    self.send("M106 P0 S255")
    self.send("M106 P1 S255")
```

Glimmer's other threads can interact with the `Machine` via a proxy object that automatically hands the call off to the machine thread:

```python
machine = machine_manager.manager

# This blocks just like it would without the proxy, but the actual execution happens on the machine's thread.
position = machine.report_position()
```

This is useful for threads that can block while waiting for the machine to do its work, but it's real magic trick is that every method also has a `promise()` version:

```python
machine = machine_manager.manager

# Schedules the call on the machine thread, but returns immediately.
position_promise = machine.report_position.promise()

# This thread can now do other work.

# Waits for the operation to complete.
position = position_promise.result()
```

This approach and the specific implementation give us three major advantages:

- Affinity: all code that interacts with the machine's serial port is run on the same thread.
- Sequential ordering: all calls are queued and made one at a time, in order.
- Sync/async agnostic: this can be used in both blocking, sync code and async, non-blocking code.

This functionality is largely provided by the `Promise`, `SequentialDispatcher`, and `DeferredObjectProxy` classes, which work together to *defer* calls to the machine class to its own thread:

```mermaid
sequenceDiagram
  autonumber
  participant other as Other Threads
  participant proxy as MachineProxy
  participant dispatcher as Machine Thread Dispatcher
  participant machine as Machine
  participant port as Serial Port
  other->>+proxy: report_position()
  proxy-->>other: Promise
  proxy->>+dispatcher: defer(report_position)
  deactivate proxy
  Note over dispatcher: dispatch_one()
  dispatcher->>+machine: report_position()
  machine->>+port: M114
  port-->>-machine: X:0 Y:0
  machine-->>-dispatcher: X:0 Y:0
  dispatcher-->>other: Promise.resolve()
  Note over other: Promise.result()
```

While there's a few layers involved, the fundamental idea is **deferring** a function call to another thread and getting a **promise** back. The rest is sugar. Overall, this approach is much less complex conceptually and practically than the approach taken in the machine vision vignette.

The comments in `dispatcher.py` go into much greater detail on the implementation and comparison with similar strategies.

[asyncio]: https://docs.python.org/3/library/asyncio.html
