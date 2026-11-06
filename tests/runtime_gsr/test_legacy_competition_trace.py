from types import SimpleNamespace

import pytest

from engine.competition import CompetitionKernel


def assemblies():
    return [SimpleNamespace(subpopulation="a", assembly_id="a", input=0.0, output=lambda: 0.8),
            SimpleNamespace(subpopulation="b", assembly_id="b", input=0.0, output=lambda: 0.2)]


def test_competition_without_explicit_trace_does_not_create_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    kernel = CompetitionKernel()
    assert kernel.apply(assemblies(), 0.01) > 0
    assert not list(tmp_path.iterdir())


def test_trace_is_opt_in_and_never_overwrites_an_existing_file(tmp_path):
    trace = tmp_path / "trace.csv"
    kernel = CompetitionKernel(trace_path=trace)
    kernel.apply(assemblies(), 0.01)
    first = trace.read_bytes()
    kernel.apply(assemblies(), 0.01)
    assert trace.read_bytes().startswith(first)
    assert len(trace.read_text().splitlines()) == 5
    complete = trace.read_bytes()

    other = CompetitionKernel(trace_path=trace)
    with pytest.raises(FileExistsError):
        other.apply(assemblies(), 0.01)
    assert trace.read_bytes() == complete


def test_opt_in_trace_does_not_change_competition_dynamics(tmp_path):
    traced_assemblies = assemblies()
    plain_assemblies = assemblies()
    traced = CompetitionKernel(trace_path=tmp_path / "trace.csv")
    plain = CompetitionKernel()
    for _ in range(3):
        assert traced.apply(traced_assemblies, 0.01) == plain.apply(plain_assemblies, 0.01)
    assert traced.last_dominance_map == plain.last_dominance_map
    assert [item.input for item in traced_assemblies] == [item.input for item in plain_assemblies]
