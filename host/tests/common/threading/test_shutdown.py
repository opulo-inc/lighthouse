# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time

from glimmer.common.threading import BaseThread, shutdown


def test_well_behaved_shutdown():
    exit_event = threading.Event()
    exited_event = threading.Event()

    def task():
        _ = exit_event.wait()
        exited_event.set()

    t = BaseThread(task)

    def shutdown_task(_):
        print("called")
        exit_event.set()

    t.promise.add_settled_callback(shutdown_task)

    t.start()

    shutdown.shutdown_managed_threads(timeout=0.1, show_warnings=False)

    assert not t.is_alive
    assert exited_event.is_set()


def test_greedy_shutdown():
    exited_event = threading.Event()

    def task():
        try:
            while True:
                time.sleep(0)
        except SystemExit:
            exited_event.set()

    t = BaseThread(task)

    t.start()

    # Should force the thread to shutdown by raising SystemExit
    shutdown.shutdown_managed_threads(timeout=0, show_warnings=False)

    assert exited_event.wait(1)

    assert not t.is_alive
