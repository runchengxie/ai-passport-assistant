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
    data['output'][1]['content'][0]['text'] *= 1000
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


async def test_sources_cannot_be_detached_from_discarded_text():
    data = result()
    data['output'][1]['content'].insert(0, {'type': 'output_text', 'text': 'A' * 6000, 'annotations': []})
    state, factory = transport(data)
    evidence = await SearchClient('secret', http_client=factory).search('now')
    assert evidence['text'] == '晴，20度。'
    assert evidence['sources'] == [{'title': 'Weather', 'url': 'https://example.com/weather'}]


async def test_oversized_cited_part_is_rejected_instead_of_detaching_its_citation():
    data = result()
    data['output'][1]['content'][0]['text'] = 'A' * 6000 + 'cited B'
    _, factory = transport(data)
    with pytest.raises(SearchFailure):
        await SearchClient('secret', http_client=factory).search('now')


async def test_sixth_distinct_source_does_not_leave_its_claim_in_evidence():
    data = result()
    data['output'][1]['content'] = [
        {'type': 'output_text', 'text': 'claim' + str(i), 'annotations': [
            {'type': 'url_citation', 'url': 'https://example.com/' + str(i), 'title': str(i)}]}
        for i in range(6)]
    _, factory = transport(data)
    evidence = await SearchClient('secret', http_client=factory).search('now')
    assert len(evidence['sources']) == 5 and 'claim5' not in evidence['text']
    assert 'claim4' in evidence['text']


async def test_weather_uses_citeable_forecast_websites_not_unsourced_widget():
    state, factory = transport(result())
    evidence = await SearchClient('secret', http_client=factory).search('上海明天的天气', category='weather')
    assert evidence['status'] == 'searched'
    assert state['requests'][0][2]['json']['tools'][0]['filters'] == {'allowed_domains': [
        'weather.com.cn', 'nmc.cn', 'cma.gov.cn', 'weather.gov', 'metoffice.gov.uk',
        'weather.com', 'meteofrance.com', 'jma.go.jp', 'bom.gov.au']}


async def test_general_search_stays_unrestricted_and_category_is_validated():
    state, factory = transport(result())
    client = SearchClient('secret', http_client=factory)
    await client.search('Python最新版本', category='general')
    assert 'filters' not in state['requests'][0][2]['json']['tools'][0]
    with pytest.raises(SearchFailure): await client.search('hi', category='run_command')
    assert len(state['requests']) == 1


@pytest.fixture
def shanghai_midnight(monkeypatch):
    import os
    import time
    from datetime import datetime, timezone
    old_tz = os.environ.get('TZ')
    os.environ['TZ'] = 'Asia/Shanghai'
    time.tzset()
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None): return datetime(2026, 12, 4, 16, 30, tzinfo=timezone.utc)
    monkeypatch.setattr('passport_assistant.search.datetime', Clock)
    monkeypatch.setattr('passport_assistant.realtime.datetime', Clock)
    try: yield
    finally:
        if old_tz is None: os.environ.pop('TZ', None)
        else: os.environ['TZ'] = old_tz
        time.tzset()


async def test_relative_dates_use_host_local_day_after_midnight(shanghai_midnight):
    state, factory = transport(result())
    await SearchClient('secret', http_client=factory).search('上海明天的天气')
    assert '2026-12-05T00:30+08:00' in state['requests'][0][2]['json']['input']
