from validators import is_valid_title


def test_normal_title_is_valid():
    assert is_valid_title("Team meeting")


def test_empty_title_is_invalid():
    assert not is_valid_title("")


def test_title_of_only_spaces_is_invalid():
    assert not is_valid_title("     ")


def test_title_of_199_characters_is_valid():
    assert is_valid_title("a" * 199)


def test_title_of_200_characters_is_valid():
    # The spec says explicitly: "200 is allowed."
    assert is_valid_title("a" * 200)


def test_title_of_201_characters_is_invalid():
    assert not is_valid_title("a" * 201)
