from memory.working_memory.working_item import WorkingItem
from memory.working_memory.working_memory_policy import WorkingMemoryPolicy
from memory.working_memory.working_memory_buffer import WorkingMemoryBuffer


def test_buffer_respects_capacity() -> None:
    policy = WorkingMemoryPolicy(decay_rate=1.0, min_strength=0.0)
    buffer = WorkingMemoryBuffer(capacity=2, policy=policy)

    buffer.insert(WorkingItem("a", None, 1.0, 0))
    buffer.insert(WorkingItem("b", None, 0.9, 0))
    buffer.insert(WorkingItem("c", None, 0.8, 0))

    items = buffer.items()
    assert len(items) == 2
    assert {i.key for i in items} == {"a", "b"}


def test_buffer_decay_and_eviction() -> None:
    
    policy = WorkingMemoryPolicy(decay_rate=0.5, min_strength=0.2)
    buffer = WorkingMemoryBuffer(capacity=5, policy=policy)

    buffer.insert(WorkingItem("x", None, 1.0, 0))
    buffer.step(current_step=3)

    assert len(buffer.items()) == 0


def test_decay_applies_only_elapsed_steps_and_is_idempotent_at_same_tick() -> None:
    policy = WorkingMemoryPolicy(decay_rate=0.5, min_strength=0.0)
    stepped = WorkingMemoryBuffer(capacity=2, policy=policy)
    direct = WorkingMemoryBuffer(capacity=2, policy=policy)
    item = WorkingItem("x", None, 1.0, 0)
    stepped.insert(item)
    direct.insert(item)
    stepped.step(current_step=1)
    stepped.step(current_step=2)
    direct.step(current_step=2)
    assert stepped.items()[0].strength == direct.items()[0].strength == 0.25
    stepped.step(current_step=2)
    assert stepped.items()[0].strength == 0.25


def test_decay_uses_current_bias_only_for_new_elapsed_steps() -> None:
    policy = WorkingMemoryPolicy(decay_rate=0.5, min_strength=0.0)
    buffer = WorkingMemoryBuffer(capacity=2, policy=policy)
    buffer.insert(WorkingItem("x", None, 1.0, 0))
    buffer.step(current_step=1)
    policy.set_decay_bias(bias=0.5)
    buffer.step(current_step=2)
    assert buffer.items()[0].strength == 0.125
