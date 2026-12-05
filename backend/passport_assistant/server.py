import asyncio
import time
import json
import hmac
import ssl
from contextlib import aclosing
from http import HTTPStatus
from websockets.asyncio.server import serve as websocket_serve
from websockets.exceptions import ConnectionClosed
from .session import Session, ProtocolError
from .error_catalog import request_message


def serve(config, provider):
    async def authorize(connection, request):
        try:
            authorized = hmac.compare_digest(
                request.headers.get("Authorization", ""), f"Bearer {config.token}"
            )
        except Exception:
            authorized = False
        if not authorized:
            return connection.respond(
                HTTPStatus.UNAUTHORIZED, "Authentication required\n"
            )
        if request.path != "/xiaozhi/v1/":
            return connection.respond(HTTPStatus.NOT_FOUND, "Not found\n")

    async def handle(ws):
        session = Session(config.recording_timeout)
        pending = None

        async def failure(code=None):
            await ws.send(
                json.dumps(
                    {
                        "type": "alert",
                        "status": "Audio error",
                        "message": request_message(code, session.locale),
                        "emotion": "sad",
                        "session_id": session.id,
                    }
                )
            )
            await ws.send(
                json.dumps({"type": "tts", "state": "stop", "session_id": session.id})
            )

        async def respond():
            try:
                async with asyncio.timeout(config.response_timeout):
                    if provider is None:
                        raise ProtocolError("Voice provider not configured")
                    async with aclosing(provider.respond(session)) as response_events:
                        async for event in response_events:
                            if isinstance(event, dict):
                                event = {"session_id": session.id, **event}
                                event = json.dumps(event, ensure_ascii=False)
                            await ws.send(event)
            except asyncio.CancelledError:
                raise
            except ConnectionClosed:
                pass
            except Exception as error:
                try:
                    await failure(getattr(error, "code", None))
                except ConnectionClosed:
                    pass
            finally:
                session.abort()

        async def stop_pending():
            nonlocal pending
            if pending:
                pending.cancel()
                await asyncio.gather(pending, return_exceptions=True)
                pending = None

        try:
            while True:
                timeout = (
                    max(
                        0, session.started + config.recording_timeout - time.monotonic()
                    )
                    if session.state == "listening"
                    else None
                )
                try:
                    async with asyncio.timeout(timeout):
                        raw = await ws.recv()
                except TimeoutError:
                    session.abort()
                    await failure("recording_timeout")
                    continue
                # Cancel before session state is mutated by a new request.
                try:
                    events = session.accept(raw)
                except ProtocolError:
                    await ws.close(
                        code=1008, reason="Invalid protocol or recording limit"
                    )
                    break
                if any(
                    e.get("type") == "tts" and e.get("state") == "stop" for e in events
                ):
                    await stop_pending()
                for event in events:
                    if event["type"] == "_respond":
                        await stop_pending()
                        pending = asyncio.create_task(respond())
                    else:
                        await ws.send(json.dumps(event, ensure_ascii=False))
        except ConnectionClosed:
            pass
        finally:
            await stop_pending()
            session.audio.clear()
            session.history.clear()

    tls = None
    if config.tls_cert:
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2
        tls.load_cert_chain(config.tls_cert, config.tls_key)
    return websocket_serve(
        handle,
        config.host,
        config.port,
        process_request=authorize,
        ssl=tls,
        max_size=65536,
        max_queue=16,
        write_limit=32768,
        ping_interval=20,
        ping_timeout=20,
        close_timeout=3,
    )
