from ai_workspace.finetune.agreement import agreement


def test_only_posts_both_models_labelled_are_compared():
    teacher = {"a": "models", "b": "tools", "c": "research"}
    student = {"a": "models", "b": "business", "d": "tools"}

    assert agreement(teacher, student) == (1, 2)


def test_no_shared_posts_means_nothing_to_compare():
    assert agreement({"a": "models"}, {}) == (0, 0)
