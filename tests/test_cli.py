import json
import re
from datetime import datetime
from pathlib import Path

import pytest

from tracespec import cli
from tracespec.generation.number_check import FindingKind
from tracespec.generation.results import GenerationResult, save_result
from tracespec.llm import ProviderError, config

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples" / "bcm_requirements.csv"


@pytest.fixture(autouse=True)
def no_personal_settings(tmp_path, monkeypatch):
    """Keep the developer's own .env file and variables out of the tests."""
    monkeypatch.chdir(tmp_path)
    for name in (config.PROVIDER, config.BASE_URL, config.MODEL, config.API_KEY):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def out(tmp_path):
    return tmp_path / "output" / "drafts.json"


@pytest.fixture
def two_requirements(write_csv):
    return write_csv("id,title,description\nR1,Cold,At -40 °C\nR2,Lamp,On\n")


@pytest.fixture
def use_provider(monkeypatch):
    def use(provider):
        monkeypatch.setattr(
            cli.generate, "create_provider", lambda settings, name: provider
        )
        return provider

    return use


def run(file, out, *options):
    return cli.main(["generate", str(file), "--out", str(out), *options])


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_offline_run_over_all_examples(out, capsys):
    assert run(EXAMPLES, out, "--provider", "mock") == 0

    result = read(out)
    assert len({t["requirement_id"] for t in result["test_cases"]}) == 27
    assert all(t["title"].startswith("[MOCK]") for t in result["test_cases"])
    assert result["failures"] == []
    assert (result["provider"], result["model"]) == ("mock", "mock")
    assert result["source_file"] == str(EXAMPLES)
    assert datetime.fromisoformat(result["created_at"]).tzinfo is not None
    output = capsys.readouterr().out
    assert "[27/27] BCM-027: 4 drafts" in output
    assert "108 drafts for 27 of 27 requirements, 0 failed" in output


def test_only_selected_requirements(out):
    assert run(
        EXAMPLES, out, "--provider", "mock", "--only", "BCM-001", "--only", "BCM-002"
    ) == 0

    ids = {t["requirement_id"] for t in read(out)["test_cases"]}
    assert ids == {"BCM-001", "BCM-002"}


def test_unknown_requirement_id(out, capsys):
    assert run(EXAMPLES, out, "--provider", "mock", "--only", "BCM-999") == 2

    assert "BCM-999" in capsys.readouterr().err
    assert not out.exists()


def test_import_errors_are_shown_and_nothing_is_sent(
    write_csv, out, capsys, use_provider, scripted_provider
):
    provider = use_provider(scripted_provider([]))
    file = write_csv("id,title,description\nR1,,Text\n")

    assert run(file, out) == 2

    assert "row 2: 'title' is empty" in capsys.readouterr().err
    assert provider.requests == []


def test_import_warnings_are_shown(write_csv, out, capsys):
    file = write_csv("id,title,description,owner\nR1,T,D,Sam\n")

    assert run(file, out, "--provider", "mock") == 0
    assert "column 'owner' was ignored" in capsys.readouterr().err


def test_no_provider_chosen(two_requirements, out, capsys):
    assert run(two_requirements, out) == 2
    assert "mock or openai" in capsys.readouterr().err


def test_provider_is_read_from_the_env_file(two_requirements, out, tmp_path):
    (tmp_path / ".env").write_text("TRACESPEC_PROVIDER=mock\n", encoding="utf-8")

    assert run(two_requirements, out) == 0


def test_partial_failure(
    two_requirements, out, capsys, use_provider, scripted_provider, make_answer
):
    use_provider(scripted_provider(["bad", "bad", "bad", make_answer()]))

    assert run(two_requirements, out) == 1

    result = read(out)
    assert [t["requirement_id"] for t in result["test_cases"]] == ["R2"]
    assert [f["requirement_id"] for f in result["failures"]] == ["R1"]
    assert "not valid JSON" in result["failures"][0]["reason"]
    assert "1 drafts for 1 of 2 requirements, 1 failed" in capsys.readouterr().out


def test_server_and_model_are_shown_before_the_first_request(
    two_requirements, out, capsys, use_provider, scripted_provider
):
    provider = use_provider(scripted_provider([]))

    def fail_after_reading_output(messages):
        shown = capsys.readouterr().out
        assert provider.address in shown and provider.model in shown
        raise ProviderError("server is down")

    provider.complete = fail_after_reading_output

    assert run(two_requirements, out) == 1
    assert len(read(out)["failures"]) == 2


def test_interrupted_run_keeps_drafts_and_lists_the_rest(
    two_requirements, out, use_provider, scripted_provider, make_answer
):
    provider = use_provider(scripted_provider([make_answer()]))
    answer_first = provider.complete

    def interrupt_second(messages):
        if provider.requests:
            raise KeyboardInterrupt
        return answer_first(messages)

    provider.complete = interrupt_second

    assert run(two_requirements, out) == 1
    result = read(out)
    assert [t["requirement_id"] for t in result["test_cases"]] == ["R1"]
    assert [f["requirement_id"] for f in result["failures"]] == ["R2"]


def test_existing_result_is_kept_unless_forced(two_requirements, out, capsys):
    out.parent.mkdir()
    out.write_text("earlier result")

    assert run(two_requirements, out, "--provider", "mock") == 2
    assert out.read_text() == "earlier result"
    assert "--force" in capsys.readouterr().err

    assert run(two_requirements, out, "--provider", "mock", "--force") == 0
    assert len(read(out)["test_cases"]) == 8


def test_requirements_file_is_never_overwritten(two_requirements):
    before = two_requirements.read_bytes()

    assert run(two_requirements, two_requirements, "--provider", "mock", "--force") == 2
    assert two_requirements.read_bytes() == before


def test_result_file_is_readable_utf8_and_leaves_no_partial_file(tmp_path):
    result = GenerationResult(
        source_file="Prüfung -40 °C.csv",
        provider="mock",
        model="mock",
        created_at=datetime(2026, 1, 1),
    )
    path = tmp_path / "result.json"

    save_result(result, path)

    assert "Prüfung -40 °C.csv" in path.read_text(encoding="utf-8")
    assert GenerationResult.model_validate_json(path.read_bytes()) == result
    assert list(tmp_path.iterdir()) == [path]


def test_failed_write_keeps_the_old_file_and_cleans_up(tmp_path, monkeypatch):
    path = tmp_path / "result.json"
    path.write_text("old")
    result = GenerationResult(
        source_file="a", provider="mock", model="mock", created_at=datetime(2026, 1, 1)
    )

    def fail(source, target):
        raise PermissionError("file is open elsewhere")

    monkeypatch.setattr("tracespec.generation.results.os.replace", fail)

    with pytest.raises(PermissionError):
        save_result(result, path)
    assert path.read_text() == "old"
    assert list(tmp_path.iterdir()) == [path]


# Number findings


def test_drafts_with_unsupported_numbers_are_counted_and_kept(
    write_csv, out, capsys, use_provider, scripted_provider, make_answer
):
    file = write_csv("id,title,description\nR1,Fuse,Off above 100 N\nR2,Lamp,On\n")
    provider = use_provider(
        scripted_provider(
            [
                make_answer(
                    {"expected_result": "Off within 7 s"},
                    {"expected_result": "Off at 101 N"},
                    {"expected_result": "Off"},
                ),
                make_answer({"expected_result": "On after 3 s"}, {"expected_result": "On"}),
            ]
        )
    )

    assert run(file, out) == 0

    assert len(provider.requests) == 2  # the model is not asked again
    result = read(out)
    assert result["test_cases"][0]["expected_result"] == "Off within 7 s"
    assert [
        (f["test_case_id"], f["value"], f["kind"]) for f in result["number_findings"]
    ] == [
        ("TC-R1-01", "7 s", "not_in_requirement"),
        ("TC-R1-02", "101 N", "test_point"),
        ("TC-R2-01", "3 s", "not_in_requirement"),
    ]
    output = capsys.readouterr().out
    assert "R1: 3 drafts, 1 to check" in output
    assert "5 drafts for 2 of 2 requirements" in output
    assert "Drafts to check: 2." in output


def test_only_test_points_need_no_check(
    write_csv, out, capsys, use_provider, scripted_provider, make_answer
):
    file = write_csv("id,title,description\nR1,Fuse,Off above 100 N\n")
    use_provider(scripted_provider([make_answer({"expected_result": "Off at 101 N"})]))

    assert run(file, out) == 0
    assert "to check" not in capsys.readouterr().out
    assert len(read(out)["number_findings"]) == 1


def test_findings_survive_saving_and_older_files_still_load(two_requirements, out):
    run(two_requirements, out, "--provider", "mock")
    data = read(out)
    finding = {
        "test_case_id": "TC-R1-01",
        "value": "7 s",
        "kind": "not_in_requirement",
        "message": "m",
    }
    result = GenerationResult.model_validate(data | {"number_findings": [finding]})
    save_result(result, out)
    assert GenerationResult.model_validate_json(out.read_bytes()) == result

    del data["number_findings"]
    assert GenerationResult.model_validate(data).number_findings == []


def test_documented_finding_kinds_match_the_code():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme.split("### Number findings")[1]

    assert set(re.findall(r"^\| `(\w+)` \|", section, re.MULTILINE)) == set(FindingKind)
