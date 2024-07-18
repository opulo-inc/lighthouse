# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from blinker import signal

on_connected = signal("gcodeio.connected")
on_disconnected = signal("gcodeio.disconnected")
on_state_changed = signal("gcodeio.state_changed")
