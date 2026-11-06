from memory.attention.attention_item import AttentionItem
from memory.attention.attention_policy import AttentionPolicy
from memory.attention.attention_field import AttentionField


def test_attention_field_add_and_step() -> None:
    policy = AttentionPolicy(
        decay_rate=0.5,
        min_gain=0.1,
        max_gain=1.0,
    )

    field = AttentionField(policy=policy)

    field.add(AttentionItem("a", 1.0, 0))
    field.add(AttentionItem("b", 0.5, 0))

    field.step(current_step=2)

    items = field.items()
    assert len(items) > 0
    assert all(i.gain <= 1.0 for i in items)


def test_attention_field_suppresses_weak_items() -> None:
    policy = AttentionPolicy(
        decay_rate=0.5,
        min_gain=0.3,
        max_gain=1.0,
    )

    field = AttentionField(policy=policy)
    field.add(AttentionItem("x", 0.2, 0))

    field.step(current_step=1)

    assert len(field.items()) == 0


def test_attention_decay_is_independent_of_intermediate_steps() -> None:
    policy = AttentionPolicy(decay_rate=0.5, min_gain=0.0, max_gain=1.0)
    stepped = AttentionField(policy=policy)
    direct = AttentionField(policy=policy)
    first = AttentionItem("first", 1.0, 0)
    second = AttentionItem("second", 1.0, 1)
    stepped.add(first)
    stepped.add(second)
    stepped.step(current_step=1)
    stepped.step(current_step=2)
    direct.ingest([first, second])
    direct.step(current_step=2)

    assert [item.gain for item in stepped.items()] == [item.gain for item in direct.items()]


def test_normalization_does_not_keep_a_faded_single_item_alive() -> None:
    policy = AttentionPolicy(decay_rate=0.5, min_gain=0.05, max_gain=1.0)
    field = AttentionField(policy=policy)
    field.add(AttentionItem("brief", 0.2, 0))
    field.step(current_step=1)
    assert len(field.items()) == 1
    field.step(current_step=2)
    assert field.items() == []
