# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from blinker import signal

connected = signal("gcodeio.connected")
disconnected = signal("gcodeio.disconnected")
