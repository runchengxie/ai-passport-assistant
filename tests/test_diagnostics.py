import pytest
from passport_assistant.diagnostics import StageTrace


def test_trace_contains_only_approved_numeric_fields():
    lines=[];trace=StageTrace(123,2,emit=lines.append)
    trace.mark(7,'request_start');trace.mark(7,'token=secret transcript=private')
    trace.mark(True,'request_start')
    assert len(lines)==1 and 'rid=7 event=request_start' in lines[0]
    assert 'secret' not in lines[0] and 'private' not in lines[0]
    for boot,link in [('token',1),(True,1),(1,'secret')]:
        with pytest.raises(ValueError):StageTrace(boot,link)
