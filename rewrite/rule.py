"""Selection rule for maximal abc runs that pass the bijective identifier check."""


def qualifies(length: int, changed: int) -> bool:
    """Count differing token positions, including repeated occurrences of the same name."""
    return 0 <= changed <= length and (length >= 80 or (length >= 64 and changed <= 1))
