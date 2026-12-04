import json
import pytest
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus, ConnectionClosed
from passport_assistant.config import Config
from passport_assistant.server import serve
from test_protocol import HELLO

TOKEN = "test-device-token-with-32-characters"


@pytest.mark.parametrize("header", [None, "Bearer wrong"])
async def test_unauthorized_never_opens_session(header):
    async with serve(Config("127.0.0.1", 0, TOKEN), None) as server:
        port = server.sockets[0].getsockname()[1]
        with pytest.raises(InvalidStatus) as exc:
            async with connect(
                f"ws://127.0.0.1:{port}/xiaozhi/v1/",
                additional_headers={} if header is None else {"Authorization": header},
            ):
                pass
        assert exc.value.response.status_code == 401


async def test_authenticated_hello_and_oversize_close():
    async with serve(Config("127.0.0.1", 0, TOKEN), None) as server:
        port = server.sockets[0].getsockname()[1]
        async with connect(
            f"ws://127.0.0.1:{port}/xiaozhi/v1/",
            additional_headers={"Authorization": f"Bearer {TOKEN}"},
        ) as ws:
            await ws.send(json.dumps(HELLO))
            assert json.loads(await ws.recv())["type"] == "hello"
            await ws.send("x" * 65537)
            with pytest.raises(ConnectionClosed):
                await ws.recv()


def test_config_rejects_blank_or_short_token():
    with pytest.raises(ValueError):
        Config("127.0.0.1", 0, "")
    with pytest.raises(ValueError):
        Config("127.0.0.1", 0, "short")
