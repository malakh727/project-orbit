"""Receiver-side replay protection.

AES-GCM (and the TLS record layer built on it) guarantees a record was not
modified, and that it is not replayed *inside one session*. It says nothing
about a valid measurement being submitted again later, for example by a faulty
or compromised gateway that reconnects and re-sends old data. Freshness has to
be enforced by the application: each device numbers its measurements, and the
server accepts a number only if it is higher than every number it has already
accepted from that device.
"""


class ReplayGuard:
    def __init__(self) -> None:
        self._highest_accepted: dict[str, int] = {}

    def accept(self, device_id: str, sequence_number: int) -> bool:
        """True and remember it if the number is fresh; False if it is a replay."""
        if sequence_number <= self._highest_accepted.get(device_id, 0):
            return False
        self._highest_accepted[device_id] = sequence_number
        return True
