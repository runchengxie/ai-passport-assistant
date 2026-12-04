from dataclasses import dataclass, field
from pathlib import Path
import ipaddress
import tomllib


@dataclass(frozen=True)
class Config:
    host: str
    port: int
    token: str = field(repr=False)
    response_timeout: float = 90
    recording_timeout: float = 60
    tls_cert: str | None = None
    tls_key: str | None = None

    def __post_init__(self):
        if (
            not self.token
            or len(self.token) < 24
            or any(c.isspace() for c in self.token)
        ):
            raise ValueError(
                "Device token must contain at least 24 non-whitespace characters"
            )
        ipaddress.ip_address(self.host)
        if not 0 <= self.port <= 65535 or not 0 < self.response_timeout <= 180:
            raise ValueError("Invalid port or response timeout")
        if not 0 < self.recording_timeout <= 60:
            raise ValueError("Invalid recording timeout")
        if bool(self.tls_cert) != bool(self.tls_key):
            raise ValueError("TLS requires both certificate and key")

    @classmethod
    def load(cls, path: Path):
        with path.open("rb") as stream:
            data = tomllib.load(stream)
        return cls(**data["server"])
