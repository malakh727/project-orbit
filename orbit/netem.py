"""Emulated network link between the gateway and the server.

Both ends run in one container and talk over the loopback interface. On its own
loopback is nothing like a real path: packets can be 64 kB and arrive instantly.
Before every experiment the interface is therefore made to behave like an
Ethernet path (1500-byte MTU, no segmentation offload), and Linux `tc netem`
adds a fixed one-way delay and random packet loss on top.

The 1500-byte MTU matters for the results: it is what makes a handshake flight
larger than TCP's initial congestion window (10 segments, about 14.6 kB) need an
extra round trip, exactly as it would on a real network.

Needs CAP_NET_ADMIN. The settings live in the container's own network
namespace and vanish with it; the host is never touched.
"""
import socket
import struct
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass

DEVICE = "lo"
ETHERNET_MTU = 1500
LOOPBACK_DEFAULT_MTU = 65536
NETEM_QUEUE_PACKETS = 100_000


@dataclass(frozen=True)
class NetworkProfile:
    name: str
    label: str
    delay_ms: float   # one-way; the round trip is twice this
    loss_pct: float   # independent random loss per packet, each direction
    initcwnd: int | None = None   # TCP initial congestion window in segments; None = Linux default (10)


PROFILES: dict[str, NetworkProfile] = {
    "lan": NetworkProfile("lan", "Local link", delay_ms=0, loss_pct=0),
    "wan": NetworkProfile("wan", "Long link (50 ms round trip)", delay_ms=25, loss_pct=0),
    "lossy": NetworkProfile("lossy", "Long lossy link (50 ms round trip, 1% loss)", delay_ms=25, loss_pct=1),
    # Mitigation experiment: the same long link with both ends' TCP initial window raised from 10 to 30 segments.
    "wan-iw30": NetworkProfile("wan-iw30", "Long link, initial window 30", delay_ms=25, loss_pct=0, initcwnd=30),
}
_LOOPBACK_ROUTE = ["ip", "route", "change", "local", "127.0.0.1", "dev", DEVICE, "table", "local",
                   "proto", "kernel", "scope", "host", "src", "127.0.0.1"]


def route_command(profile: NetworkProfile) -> list[str]:
    """Rewrite the loopback route with the profile's initial window (or the kernel default)."""
    if profile.initcwnd is None:
        return list(_LOOPBACK_ROUTE)
    return _LOOPBACK_ROUTE + ["initcwnd", str(profile.initcwnd), "initrwnd", str(profile.initcwnd)]


def netem_command(profile: NetworkProfile, device: str = DEVICE) -> list[str] | None:
    if not profile.delay_ms and not profile.loss_pct:
        return None
    command = ["tc", "qdisc", "replace", "dev", device, "root", "netem", "limit", str(NETEM_QUEUE_PACKETS)]
    if profile.delay_ms:
        command += ["delay", f"{profile.delay_ms:g}ms"]
    if profile.loss_pct:
        command += ["loss", f"{profile.loss_pct:g}%"]
    return command


def _run(*command: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=check, capture_output=True, text=True)


def available() -> bool:
    """True if this process may reconfigure the interface (CAP_NET_ADMIN and tc installed)."""
    try:
        probe = _run("tc", "qdisc", "replace", "dev", DEVICE, "root", "netem", "delay", "0ms", check=False)
        _run("tc", "qdisc", "del", "dev", DEVICE, "root", check=False)
        return probe.returncode == 0
    except FileNotFoundError:
        return False


def link_state(device: str = DEVICE) -> dict:
    mtu = int(_run("ip", "-o", "link", "show", device).stdout.split(" mtu ")[1].split()[0])
    offload = _run("ethtool", "-k", device).stdout
    tso_on = "tcp-segmentation-offload: on" in offload or "generic-segmentation-offload: on" in offload
    route = _run("ip", "route", "show", "table", "local", "127.0.0.1").stdout.split()
    initcwnd = int(route[route.index("initcwnd") + 1]) if "initcwnd" in route else None
    return {"mtu": mtu, "segmentation_offload": tso_on, "initcwnd": initcwnd,
            "qdisc": _run("tc", "qdisc", "show", "dev", device).stdout.strip()}


def clear(device: str = DEVICE) -> None:
    _run("tc", "qdisc", "del", "dev", device, "root", check=False)
    _run("ethtool", "-K", device, "tso", "on", "gso", "on", "gro", "on", check=False)
    _run("ip", "link", "set", "dev", device, "mtu", str(LOOPBACK_DEFAULT_MTU), check=False)
    _run(*_LOOPBACK_ROUTE, check=False)


def apply(profile: NetworkProfile, device: str = DEVICE) -> None:
    clear(device)
    _run("ip", "link", "set", "dev", device, "mtu", str(ETHERNET_MTU))
    _run("ethtool", "-K", device, "tso", "off", "gso", "off", "gro", "off")
    _run(*route_command(profile))
    if command := netem_command(profile, device):
        _run(*command)


@contextmanager
def network(profile: NetworkProfile, device: str = DEVICE):
    """Run a block of code on the emulated link, restoring the interface afterwards."""
    apply(profile, device)
    try:
        yield profile
    finally:
        clear(device)


def congestion_window(sock) -> int:
    """Current TCP congestion window of a connected socket, in segments (tcpi_snd_cwnd of Linux's tcp_info).
    On a new connection this is the initial window; it grows as sent data is acknowledged."""
    info = sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 104)
    return struct.unpack_from("I", info, 8 + 18 * 4)[0]     # 8 one-byte fields, then 32-bit fields; snd_cwnd is the 19th
