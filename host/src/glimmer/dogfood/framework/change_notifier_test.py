# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass

from .change_notifier import ChangeNotifier, notify_listeners


def test_change_notifier_basic():
    notifier = ChangeNotifier()

    # Initially has no listeners
    assert not notifier.has_listeners

    # Test adding listener
    callback_called = False

    def callback():
        nonlocal callback_called
        callback_called = True

    remove_listener = notifier.add_listener(callback)
    assert notifier.has_listeners

    # Test notify listeners
    notifier.notify_listeners()
    assert callback_called

    # Test removing listener
    callback_called = False

    remove_listener()
    assert not notifier.has_listeners

    notifier.notify_listeners()
    assert not callback_called


def test_notify_listeners_context_manager():
    notifier = ChangeNotifier()

    callback_called = False

    def callback():
        nonlocal callback_called
        callback_called = True

    notifier.add_listener(callback)

    # Test context manager
    with notify_listeners(notifier):
        pass

    assert callback_called


def test_notify_listeners_decorator():
    # Test as decorator
    @dataclass
    class Example(ChangeNotifier):
        @notify_listeners
        def some_function(self):
            pass

    notifier = Example()

    callback_called = False

    def callback():
        nonlocal callback_called
        callback_called = True

    notifier.add_listener(callback)

    notifier.some_function()
    assert callback_called
