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
    auto_submit_enabled: bool = False
    diagnostics_enabled: bool = False
    endpoint_rms: int = 450
    endpoint_min_speech_ms: int = 300
    endpoint_silence_ms: int = 900
    endpoint_no_speech_ms: int = 8000

    def __post_init__(self):
        from .endpointing import EndpointConfig
        if type(self.host) is not str or type(self.token) is not str:
            raise ValueError("Host and device token must be strings")
        if type(self.port) is not int:
            raise ValueError("Port must be an integer")
        if any(type(value) not in (int, float)
               for value in (self.response_timeout, self.recording_timeout)):
            raise ValueError("Timeouts must be numbers")
        if any(value is not None and type(value) is not str
               for value in (self.tls_cert, self.tls_key)):
            raise ValueError("TLS paths must be strings")
        if type(self.auto_submit_enabled) is not bool or type(self.diagnostics_enabled) is not bool:
            raise ValueError("Feature flags must be booleans")
        EndpointConfig(self.endpoint_rms, self.endpoint_min_speech_ms,
                       self.endpoint_silence_ms, self.endpoint_no_speech_ms)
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
