MAX_TITLE_LENGTH = 200


def is_valid_title(title):
    """Check an event title.

    THE SPECIFICATION (what it SHOULD do):
    - The title must not be empty or only spaces.
    - The title can be up to 200 characters long. 200 is allowed.
    """
    title = title.strip()
    return 0 < len(title) <= MAX_TITLE_LENGTH
