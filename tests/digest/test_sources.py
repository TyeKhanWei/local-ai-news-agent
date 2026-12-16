from ai_workspace.digest import sources


def test_every_source_has_a_name_and_an_https_address():
    listed = sources.load_sources()

    assert listed
    for source in listed:
        assert set(source) == {"name", "url"}
        assert source["url"].startswith("https://")


def test_source_names_are_unique():
    names = [source["name"] for source in sources.load_sources()]

    assert len(names) == len(set(names))
