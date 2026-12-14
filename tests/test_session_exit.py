from unittest.mock import Mock

import pytest

from shellrpg_client import app


@pytest.mark.parametrize("argv", [
    ["exit"],
    ["--server", "https://example.invalid", "exit"],
    ["--command", "shellrpg exit"],
])
def test_command_line_exit_does_not_open_a_session(monkeypatch, argv):
    read_profile = Mock(side_effect=AssertionError("exit must not read the profile"))
    connect = Mock(side_effect=AssertionError("exit must not connect"))
    monkeypatch.setattr(app, "read_profile", read_profile)
    monkeypatch.setattr(app, "ApiClient", connect)

    assert app.main(argv) == 0
    read_profile.assert_not_called()
    connect.assert_not_called()


@pytest.mark.parametrize("command", ["shellrpg exit", "  SHELLRPG   ExIt  ", "exit", "quit"])
def test_prompt_exit_stops_the_pulse_without_dispatching(monkeypatch, capsys, command):
    api = Mock(character_name="Mira", player_account_id="test-account", device_id="test-device")
    api.state.return_value = {"status": {}}
    api.matrix_health.return_value = {}
    pulse = Mock()
    monkeypatch.setattr(app, "ApiClient", Mock(return_value=api))
    monkeypatch.setattr(app, "read_profile", lambda: {"character_name": "Mira"})
    monkeypatch.setattr(app, "write_profile", Mock())
    monkeypatch.setattr(app, "start_live_status_pulse", lambda *_: (pulse.stop, pulse.thread))
    monkeypatch.setattr(app, "run_shell_command", Mock())
    monkeypatch.setattr("builtins.input", Mock(return_value=command))

    assert app.main(["--server", "https://example.invalid", "--skip-intro"]) == 0
    assert "Sitzung beendet." in capsys.readouterr().out
    api.post_command.assert_not_called()
    app.run_shell_command.assert_not_called()
    assert pulse.mock_calls[0][0] == "stop.set"
    assert pulse.mock_calls[1][0] == "thread.join"


@pytest.mark.parametrize("answers", [
    ["shellrpg exit"],
    ["Exit", "shellrpg exit"],
    ["Exit", "1", "1", "1", "shellrpg exit"],
    ["Exit", "1", "1", "1", "", "shellrpg exit"],
])
def test_wizard_exit_does_not_create_a_character(monkeypatch, answers):
    api = Mock()
    write_profile = Mock()
    monkeypatch.setattr(app, "ApiClient", Mock(return_value=api))
    monkeypatch.setattr(app, "read_profile", lambda: None)
    monkeypatch.setattr(app, "write_profile", write_profile)
    monkeypatch.setattr(app, "animate_scroll", Mock())
    monkeypatch.setattr("builtins.input", Mock(side_effect=answers))

    assert app.main(["--server", "https://example.invalid", "--skip-intro"]) == 0
    api.create_character.assert_not_called()
    write_profile.assert_not_called()
