"""Explicit POSIX USB bridge experiment; never starts or changes the backend."""
import argparse
import asyncio
import contextlib
import fcntl
import json
import os
from pathlib import Path
import ssl
import termios
import tty
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosedOK
from .config import Config
from .usb_wire import Decoder, encode, MAX_PAYLOAD, wrap_link, unwrap_link


IO_TIMEOUT = 5


class SerialPort:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        self.original = None
        try:
            fcntl.ioctl(self.fd, termios.TIOCEXCL)
            self.original = termios.tcgetattr(self.fd)
            tty.setraw(self.fd, termios.TCSANOW)
            # We do not intentionally toggle modem controls or flush input.
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.fd is None:
            return
        try:
            if self.original is not None:
                termios.tcsetattr(self.fd, termios.TCSANOW, self.original)
        finally:
            try:
                fcntl.ioctl(self.fd, termios.TIOCNXCL)
            finally:
                os.close(self.fd)
                self.fd = None

    async def ready(self, writing=False):
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        def wake():
            if not future.done():
                future.set_result(None)
        add = loop.add_writer if writing else loop.add_reader
        remove = loop.remove_writer if writing else loop.remove_reader
        add(self.fd, wake)
        try:
            await future
        finally:
            remove(self.fd)

    async def read(self):
        while True:
            try:
                data = os.read(self.fd, 256)
                if not data:
                    raise ConnectionError('USB disconnected')
                return data
            except BlockingIOError:
                await self.ready()

    async def write(self, data):
        async with asyncio.timeout(IO_TIMEOUT):
            remaining = memoryview(data)
            while remaining:
                try:
                    count = os.write(self.fd, remaining)
                    if count <= 0:
                        raise ConnectionError('USB write failed')
                    remaining = remaining[count:]
                except BlockingIOError:
                    await self.ready(writing=True)


async def bridge(port, uri, token, *, ssl_context=None):
    serial = SerialPort(port)
    ws = None
    reading = download_task = None
    options = dict(additional_headers={'Authorization': f'Bearer {token}'}, proxy=None,
                   max_size=MAX_PAYLOAD - 8, max_queue=4, write_limit=8192,
                   open_timeout=5, close_timeout=2, ping_interval=20, ping_timeout=20)
    if ssl_context is not None:
        options['ssl'] = ssl_context

    async def download(connection, link):
        async for message in connection:
            wire = encode(wrap_link(message, link) if link else message)
            # Finish an old frame before replacing a session; never splice frames.
            writing = asyncio.create_task(serial.write(wire))
            try:
                await asyncio.shield(writing)
            except asyncio.CancelledError:
                await writing
                raise

    async def stop_download():
        if download_task:
            download_task.cancel()
            result, = await asyncio.gather(download_task, return_exceptions=True)
            if isinstance(result, BaseException) and not isinstance(result, asyncio.CancelledError):
                raise result

    try:
        ws = await connect(uri, **options)
        link = 0
        hello_seen = False
        decoder = Decoder()
        loop = asyncio.get_running_loop()
        download_task = asyncio.create_task(download(ws, link))
        reading = asyncio.create_task(serial.read())
        while True:
            now_ms = int(loop.time() * 1000)
            decoder.expire(now_ms)
            deadline = decoder.deadline_ms
            timeout = None if deadline is None else max(0, (deadline - now_ms) / 1000)
            done, _ = await asyncio.wait((reading, download_task), timeout=timeout,
                                         return_when=asyncio.FIRST_COMPLETED)
            if not done:
                continue  # Expire on idle without cancelling or duplicating the pending read.
            if download_task in done:
                with contextlib.suppress(ConnectionClosedOK):
                    download_task.result()
                return
            messages = decoder.feed(reading.result(), int(loop.time() * 1000))
            reading = asyncio.create_task(serial.read())
            for raw in messages:
                incoming_link, message = unwrap_link(raw)
                hello = False
                if isinstance(message, str):
                    try:
                        body = json.loads(message)
                        hello = isinstance(body, dict) and body.get('type') == 'hello'
                    except (ValueError, TypeError):
                        pass
                if incoming_link != link and not hello:
                    continue  # A retired device link cannot send into the new session.
                if hello and (hello_seen or incoming_link != link):
                    await stop_download()
                    await ws.close()
                    ws = await connect(uri, **options)
                    link = incoming_link
                    download_task = asyncio.create_task(download(ws, link))
                if hello:
                    hello_seen = True
                async with asyncio.timeout(IO_TIMEOUT):
                    await ws.send(message)
    finally:
        if reading:
            reading.cancel()
            await asyncio.gather(reading, return_exceptions=True)
        try:
            await stop_download()
        finally:
            try:
                if ws is not None:
                    await ws.close()
            finally:
                serial.close()


def main():
    parser = argparse.ArgumentParser(description='Experimental USB serial to local backend bridge')
    parser.add_argument('--port', required=True, help='Explicit serial device; stop serial monitor first')
    parser.add_argument('--config', type=Path, required=True, help='Existing private backend config')
    args = parser.parse_args()
    config = Config.load(args.config)
    context = ssl.create_default_context(cafile=str(config.tls_cert)) if config.tls_cert else None
    # Follow the existing server bind address; wildcard binds use loopback.
    host = "127.0.0.1" if config.host == "0.0.0.0" else "::1" if config.host == "::" else config.host
    host = f"[{host}]" if ":" in host else host
    uri = f'{"wss" if context else "ws"}://{host}:{config.port}/xiaozhi/v1/'
    try:
        asyncio.run(bridge(args.port, uri, config.token, ssl_context=context))
    except KeyboardInterrupt:
        return
    except Exception as error:
        # Exception messages may contain remote payloads or private endpoint information.
        parser.exit(1, f'USB bridge stopped ({type(error).__name__}); check connection and configuration.\n')


if __name__ == '__main__':
    main()
