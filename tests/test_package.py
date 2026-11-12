import ai_workspace


def test_package_is_installed():
    """The project installs into the environment and can be imported."""
    assert ai_workspace.__doc__
