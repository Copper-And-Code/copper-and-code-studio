"""The Gamepad block: buttons from a Copper and Code Link companion on a board, from the computer's keyboard in the simulator."""

import sys
import types

from test_blocks_generation import fake_board, load


def fake_cclink(monkeypatch):
    """cclink.input as the companion's host module gives it: pad() and keys() state."""
    state = {"pad": None, "keys": (0, ()), "enabled": []}
    module = types.SimpleNamespace(
        poll=lambda: None, pad=lambda: state["pad"], keys=lambda: state["keys"],
        enable=lambda keys=False, pad=False: state["enabled"].append((keys, pad)) or "US")
    package = types.ModuleType("cclink")
    package.input = module
    monkeypatch.setitem(sys.modules, "cclink", package)
    monkeypatch.setitem(sys.modules, "cclink.input", module)
    return state


def test_board_gamepad_and_keyboard_give_the_same_buttons(monkeypatch):
    timers = fake_board(monkeypatch, {})
    state = fake_cclink(monkeypatch)
    calls = []
    pad = load("gamepad", "board")(name="pad", on_pressed=lambda b: calls.append(("+", b.button())), on_released=lambda b: calls.append(("-", b.button())))
    (poll, period), = timers
    assert period == 10 and state["enabled"] == [(True, True)] and pad.connected() is False
    state["pad"] = (1, 0x01, 0x04, 0, 0, 0, 0, 0, 0)  # D-pad up, A, Start
    poll(None)
    assert calls == [("+", "up"), ("+", "a"), ("+", "start")] and pad.pressed("a") and pad.connected()
    state["pad"] = (0, 0, 0, 400, -10, 0, 0, 0, 0)  # the stick to the right
    poll(None)
    assert calls[3:] == [("-", "up"), ("+", "right"), ("-", "a"), ("-", "start")] and pad.stick() == (78, -1)
    state["pad"] = (0, 0, 0, 0, 0, 0, 0, 0, 0)
    state["keys"] = (0, (0x50, 0x1B))  # the keyboard: Left and X
    poll(None)
    assert calls[7:] == [("+", "left"), ("-", "right"), ("+", "b")]  # in the order of BUTTONS
    pad.simulate("y", True)
    assert calls[-1] == ("+", "y") and pad.pressed("y")


def test_board_without_keyboard_keys_or_stick(monkeypatch):
    timers = fake_board(monkeypatch, {})
    state = fake_cclink(monkeypatch)
    pad = load("gamepad", "board")(name="pad", keyboard=False, stick=False)
    (poll, _), = timers
    assert state["enabled"] == [(False, True)]
    state["pad"] = (0, 0, 0, 500, 0, 0, 0, 0, 0)
    state["keys"] = (0, (0x50,))
    poll(None)
    assert not pad.pressed("right") and not pad.pressed("left")


def test_board_without_companion_does_nothing_and_says_so(monkeypatch, capsys):
    timers = fake_board(monkeypatch, {})
    monkeypatch.setitem(sys.modules, "cclink", None)  # import fails
    pad = load("gamepad", "board")(name="pad")
    assert timers == [] and pad.pressed("a") is False and pad.stick() == (0, 0) and pad.connected() is False
    assert "no Copper and Code Link companion" in capsys.readouterr().out


def test_simulator_reads_the_computer_keyboard_qt_and_sdl(monkeypatch):
    timers = fake_board(monkeypatch, {})
    driver = types.SimpleNamespace(_state=(0, 0, 0, 0, 0))
    monkeypatch.setitem(sys.modules, "display_driver", driver)
    calls = []
    pad = load("gamepad", "simulator")(name="pad", on_pressed=lambda b: calls.append(("+", b.button())), on_released=lambda b: calls.append(("-", b.button())))
    (poll, _), = timers
    for event in ((0x01000012, 1), (0x5A, 1), (0x5A, 0), (0x40000052, 1), (0x7A, 1), (0x01000012, 0)):
        driver._state = (0, 0, 0) + event
        poll(None)
    assert calls == [("+", "left"), ("+", "a"), ("-", "a"), ("+", "up"), ("+", "a"), ("-", "left")]
    assert pad.stick() == (0, -100) and pad.connected()
    driver._state = (0, 0, 0, 0x4B, 1)  # a key that is no button
    poll(None)
    assert len(calls) == 6
