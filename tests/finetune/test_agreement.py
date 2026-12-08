from ai_workspace.finetune import agreement as agreement_module
from ai_workspace.finetune.agreement import (
    agreement,
    agreement_by_topic,
    always_commonest,
    only_test_posts,
)


def test_only_posts_both_models_labelled_are_compared():
    teacher = {"a": "models", "b": "tools", "c": "research"}
    student = {"a": "models", "b": "business", "d": "tools"}

    assert agreement(teacher, student) == (1, 2)


def test_no_shared_posts_means_nothing_to_compare():
    assert agreement({"a": "models"}, {}) == (0, 0)


def test_the_lazy_baseline_always_answers_the_commonest_topic():
    teacher = {"a": "business", "b": "business", "c": "tools"}

    assert always_commonest(teacher) == ("business", 2, 3)


def test_only_test_posts_are_kept(monkeypatch):
    monkeypatch.setattr(agreement_module, "is_test_post", lambda url: url != "train")

    assert only_test_posts({"train": "tools", "a": "models"}) == {"a": "models"}


def test_agreement_is_split_by_the_teachers_topic():
    teacher = {"a": "models", "b": "models", "c": "tools"}
    student = {"a": "models", "b": "tools", "c": "tools"}

    assert agreement_by_topic(teacher, student) == {"models": (1, 2), "tools": (1, 1)}
