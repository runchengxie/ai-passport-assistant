"""Explicit POSIX USB bridge experiment; never starts or changes the backend."""
import argparse
import asyncio
import contextlib
import fcntl
import os
from pathlib import Path
import ssl
import termios
import tty
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosedOK
from .config import Config
from .usb_wire import Decoder, encode, MAX_PAYLOAD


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
    try:
        options = dict(additional_headers={'Authorization': f'Bearer {token}'}, proxy=None,
                       max_size=MAX_PAYLOAD, max_queue=4, write_limit=8192,
                       open_timeout=5, close_timeout=2, ping_interval=20, ping_timeout=20)
        if ssl_context is not None:
            options['ssl'] = ssl_context
        async with connect(uri, **options) as ws:
            async def upload():
                decoder = Decoder()
                while True:
                    for message in decoder.feed(await serial.read()):
                        async with asyncio.timeout(IO_TIMEOUT):
                            await ws.send(message)
            async def download():
                async for message in ws:
                    await serial.write(encode(message))
            tasks = [asyncio.create_task(upload()), asyncio.create_task(download())]
            try:
                done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                for task in done:
                    with contextlib.suppress(ConnectionClosedOK):
                        task.result()
            finally:
                for task in tasks:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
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
