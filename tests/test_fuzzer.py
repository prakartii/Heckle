import pytest

from examples import fixed_agent, vulnerable_agent
from heckle.corpus import DEFAULT_SEEDS
from heckle.fuzzer import Mode, fuzz
from tests.test_agents import PLANTED, signatures

BUDGET = 5000


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_guided_finds_every_planted_bug(seed: int) -> None:
    result = fuzz(vulnerable_agent.agent, execs=BUDGET, seed=seed, mode="guided")
    assert {bug.signature for bug in result.bugs} == PLANTED


@pytest.mark.parametrize("mode", ["random", "guided"])
def test_fixed_agent_has_no_bugs(mode: Mode) -> None:
    for seed in (1, 2, 3):
        assert fuzz(fixed_agent.agent, execs=BUDGET, seed=seed, mode=mode).bugs == ()


@pytest.mark.parametrize("mode", ["random", "guided"])
def test_fuzzing_is_deterministic(mode: Mode) -> None:
    first = fuzz(vulnerable_agent.agent, execs=800, seed=4, mode=mode)
    assert first == fuzz(vulnerable_agent.agent, execs=800, seed=4, mode=mode)


def test_first_found_and_hits_are_recorded() -> None:
    result = fuzz(vulnerable_agent.agent, execs=1500, seed=1)
    assert result.bugs
    for bug in result.bugs:
        assert len(DEFAULT_SEEDS) < bug.first_found <= result.executions
        assert bug.hits >= 1
        assert bug.signature in signatures(vulnerable_agent, bug.fuzz_input)


def test_only_guided_mode_grows_the_corpus() -> None:
    random = fuzz(vulnerable_agent.agent, execs=500, seed=1, mode="random")
    guided = fuzz(vulnerable_agent.agent, execs=500, seed=1, mode="guided")
    assert random.corpus_size == len(DEFAULT_SEEDS) < guided.corpus_size


def test_unknown_mode_is_rejected() -> None:
    with pytest.raises(ValueError):
        fuzz(vulnerable_agent.agent, execs=1, seed=1, mode="clever")  # type: ignore[arg-type]
