"""Simulated scientific instrument.

Produces timestamped measurement records with a device identity and a strictly
increasing sequence number. The readings are synthetic: they model the *traffic*
of a data-acquisition link (message size and rate), not a real experiment.
"""
import json
import random
from datetime import datetime, timezone

# Smallest record that still holds identity, timestamp and the four readings.
MIN_PAYLOAD_BYTES = 256
_WAVEFORM_FIELD_OVERHEAD = len(',"waveform":""')


def encode(measurement: dict) -> bytes:
    """Canonical wire encoding: compact JSON, UTF-8."""
    return json.dumps(measurement, separators=(",", ":")).encode()


class Instrument:
    """One detector. `payload_bytes` fixes the exact encoded size of every record
    by padding it with a `waveform` field (stand-in for raw detector samples)."""

    def __init__(self, device_id: str, seed: int, payload_bytes: int = MIN_PAYLOAD_BYTES,
                 first_sequence: int = 1) -> None:
        if payload_bytes < MIN_PAYLOAD_BYTES:
            raise ValueError(f"payload_bytes must be at least {MIN_PAYLOAD_BYTES}, got {payload_bytes}")
        self.device_id = device_id
        self.payload_bytes = payload_bytes
        self._rng = random.Random(seed)
        self._next_sequence = first_sequence

    def next(self) -> dict:
        record = {
            "device_id": self.device_id,
            "sequence_number": self._next_sequence,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "measurements": {
                "voltage": round(self._rng.gauss(3.30, 0.02), 3),
                "temperature": round(self._rng.gauss(24.8, 0.3), 2),
                "pressure": round(self._rng.gauss(101.3, 0.1), 2),
                "detector_count": self._rng.randint(17_000, 19_000),
            },
        }
        self._next_sequence += 1
        pad = self.payload_bytes - len(encode(record)) - _WAVEFORM_FIELD_OVERHEAD
        if pad < 0:
            raise ValueError(f"record does not fit in {self.payload_bytes} bytes")
        record["waveform"] = self._rng.randbytes((pad + 1) // 2).hex()[:pad]
        return record
