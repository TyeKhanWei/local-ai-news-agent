from ai_workspace.core import config
from ai_workspace.finetune.split import is_test_post


def test_a_post_always_lands_on_the_same_side():
    url = "https://example.com/a"

    assert {is_test_post(url) for _ in range(5)} == {is_test_post(url)}


def test_about_the_test_share_of_posts_is_set_apart():
    urls = [f"https://example.com/{number}" for number in range(2000)]

    share = sum(map(is_test_post, urls)) / len(urls)

    assert abs(share - config.TEST_SHARE) < 0.03
