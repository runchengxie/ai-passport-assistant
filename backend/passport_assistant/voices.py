"""Stable built-in Realtime voice identifiers; labels remain provider names."""
VOICES = ('marin', 'coral', 'shimmer', 'cedar', 'alloy', 'ash', 'ballad', 'echo', 'sage', 'verse')


def valid_voice(value):
    return isinstance(value, str) and value in VOICES

STYLES = ('natural', 'bright', 'soft')

def valid_style(value):
    return isinstance(value, str) and value in STYLES
