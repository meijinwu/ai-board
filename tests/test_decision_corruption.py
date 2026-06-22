import json

import pytest

from ai_board.cli import app


def _write_records(rundir, records):
    text = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records)
    (rundir() / "decisions.jsonl").write_text(text, encoding="utf-8")


def _valid_record(**overrides):
    record = {
        "id": "D1",
        "decision": "采用本地 CLI",
        "decided_by": "human",
        "status": "accepted",
        "timestamp": "2026-06-22T10:00:00+08:00",
    }
    record.update(overrides)
    return record


@pytest.mark.parametrize(
    "records",
    [
        [_valid_record(), _valid_record(decision="重复 ID")],
        [_valid_record(status="invalid")],
        [_valid_record(timestamp="not-a-time")],
        [_valid_record(extra="unknown")],
        [_valid_record(supersedes="D2")],
        [_valid_record(id="D2"), _valid_record(id="D1", supersedes="D9")],
    ],
)
def test_corrupt_ledger_blocks_list_finalize_and_export(runner, idea, rundir, records):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    _write_records(rundir, records)

    assert runner.invoke(app, ["decision", "list"]).exit_code == 4
    assert runner.invoke(app, ["decision", "finalize", "--confirm"]).exit_code == 4


def test_corrupt_existing_ledger_blocks_add(runner, idea, rundir):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    _write_records(rundir, [_valid_record(), _valid_record(decision="重复 ID")])
    result = runner.invoke(
        app,
        ["decision", "add", "--decision", "新决策", "--decided-by", "human"],
    )
    assert result.exit_code == 4


def test_corrupt_ledger_blocks_export(runner, idea, rundir):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    state_path = rundir() / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state["state"] = "DECIDED"
    state_path.write_text(json.dumps(state), encoding="utf-8")
    _write_records(rundir, [_valid_record(), _valid_record(decision="重复 ID")])

    result = runner.invoke(app, ["export", "--confirm-content"])
    assert result.exit_code == 4
    assert not (rundir() / "export").exists()


def test_missing_and_wrong_typed_fields_are_rejected(runner, idea, rundir):
    assert runner.invoke(app, ["init", str(idea)]).exit_code == 0
    record = _valid_record()
    del record["decision"]
    _write_records(rundir, [record])
    assert runner.invoke(app, ["decision", "list"]).exit_code == 4

    _write_records(rundir, [_valid_record(decision=123)])
    assert runner.invoke(app, ["decision", "list"]).exit_code == 4
