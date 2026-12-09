from ai_workspace.core import config
from ai_workspace.finetune.split import is_test_post, part_of


def test_a_post_always_lands_on_the_same_side():
    url = "https://example.com/a"

    assert {is_test_post(url) for _ in range(5)} == {is_test_post(url)}


def test_about_the_test_share_of_posts_is_set_apart():
    urls = [f"https://example.com/{number}" for number in range(2000)]

    share = sum(map(is_test_post, urls)) / len(urls)

    assert abs(share - config.TEST_SHARE) < 0.03


def test_every_post_is_in_exactly_one_part_in_about_the_set_shares():
    urls = [f"https://example.com/{number}" for number in range(2000)]

    parts = [part_of(url) for url in urls]

    assert set(parts) == {"train", "valid", "test"}
    assert abs(parts.count("valid") / len(urls) - config.VALID_SHARE) < 0.03
    assert all(
        (part == "test") == is_test_post(url)
        for url, part in zip(urls, parts, strict=True)
    )
