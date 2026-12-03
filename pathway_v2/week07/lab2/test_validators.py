from validators import is_valid_title


def test_normal_title_is_valid():
    # Arrange: make a normal title
    title = "Club Championship 2026"
    # Act: call the function
    result = is_valid_title(title)
    # Assert: a normal title SHOULD be valid
    assert result is True


def test_empty_title_is_not_valid():
    # Arrange: make an EMPTY title
    title = ""
    # Act: call the function
    result = is_valid_title(title)
    # Assert: an empty title should NOT be valid
    assert result is False
