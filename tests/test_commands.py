import typer

from ai_board.cli import app


def test_exactly_five_top_level_commands():
    cli = typer.main.get_command(app)
    assert set(cli.commands.keys()) == {"init", "status", "round", "decision", "export"}


def test_help_runs(runner):
    assert runner.invoke(app, ["--help"]).exit_code == 0
