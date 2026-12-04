"""Search must return actual cited evidence, never manufacture live retrieval."""
import asyncio
import json
from contextlib import asynccontextmanager

import pytest

from passport_assistant.search import SearchClient, SearchFailure


def result():
    return {'status': 'completed', 'output': [
        {'type': 'web_search_call', 'status': 'completed'},
        {'type': 'message', 'content': [{'type': 'output_text', 'text': '晴，20度。',
          'annotations': [{'type': 'url_citation', 'title': 'Weather', 'url': 'https://example.com/weather'},
                          {'type': 'url_citation', 'title': 'unsafe', 'url': 'javascript:alert(1)'}]}]}]}


def transport(payload=None, status=200, block=False):
    state = {'requests': [], 'closed': False}
    class Response:
        status_code = status
        async def aiter_bytes(self):
            if block:
                await asyncio.Future()
            yield payload if isinstance(payload, bytes) else json.dumps(payload).encode()
    class Client:
        @asynccontextmanager
        async def stream(self, method, url, **kwargs):
            state['requests'].append((method, url, kwargs))
            try:
                yield Response()
            finally:
                state['closed'] = True
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
    return state, lambda **kwargs: Client()


async def test_search_extracts_bounded_citations_and_forces_real_search(tmp_path):
    data = result()
    data['output'][1]['content'][0]['text'] *= 4000
    state, factory = transport(data)
    report = tmp_path / 'sources.html'
    evidence = await SearchClient('private-key', http_client=factory, report=report).search('上海天气')
    assert len(evidence['text']) == 6000
    assert evidence['sources'] == [{'title': 'Weather', 'url': 'https://example.com/weather'}]
    method, url, request = state['requests'][0]
    assert method == 'POST' and url == 'https://api.openai.com/v1/responses'
    assert request['json']['store'] is False
    assert request['json']['tool_choice'] == 'required'
    assert request['json']['max_tool_calls'] == 1
    assert state['closed']
    html = report.read_text()
    assert 'https://example.com/weather' in html and 'javascript:' not in html
    assert '上海天气' not in html and 'private-key' not in html


@pytest.mark.parametrize('query', ['', ' ', 'x' * 401, None, {'query': 'hi'}])
async def test_invalid_query_never_uses_network(query):
    state, factory = transport(result())
    with pytest.raises(SearchFailure):
        await SearchClient('secret', http_client=factory).search(query)
    assert state['requests'] == []


@pytest.mark.parametrize('data', [
    {'status': 'completed', 'output': []},
    {'status': 'incomplete', 'output': result()['output']},
    {'status': 'completed', 'output': result()['output'][1:]},
    {'status': 'completed', 'output': [{'type': 'web_search_call', 'status': 'completed'}]},
    {'status': 'completed', 'output': [{'type': 'web_search_call', 'status': 'completed'},
        {'type': 'message', 'content': [{'type': 'output_text', 'text': 'unsourced', 'annotations': []}]}]},
    b'not json', b'x' * (256 * 1024 + 1),
])
async def test_missing_search_sources_and_invalid_or_oversized_response_fail(data):
    state, factory = transport(data)
    with pytest.raises(SearchFailure) as error:
        await SearchClient('secret', http_client=factory).search('current facts')
    assert 'secret' not in str(error.value)
    assert len(state['requests']) == 1 and state['closed']


async def test_provider_failure_is_sanitized_without_retry():
    state, factory = transport(b'private provider error', status=401)
    with pytest.raises(SearchFailure) as error:
        await SearchClient('secret', http_client=factory).search('now')
    assert str(error.value) == 'search_unavailable'
    assert len(state['requests']) == 1 and state['closed']


async def test_cancel_closes_search_and_does_not_retry():
    state, factory = transport(block=True)
    task = asyncio.create_task(SearchClient('secret', http_client=factory).search('now'))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError): await task
    assert state['closed'] and len(state['requests']) == 1


async def test_timeout_closes_search_without_retry(monkeypatch):
    import passport_assistant.search as search
    monkeypatch.setattr(search, 'SEARCH_TIMEOUT', .01)
    state, factory = transport(block=True)
    with pytest.raises(SearchFailure):
        await SearchClient('secret', http_client=factory).search('now')
    assert state['closed'] and len(state['requests']) == 1
