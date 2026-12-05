import socket
import threading
from time import perf_counter

import pytest

from orbit import netem
from orbit.netem import PROFILES, NetworkProfile, netem_command

needs_net_admin = pytest.mark.skipif(not netem.available(), reason="needs CAP_NET_ADMIN (use ./run.sh test)")


def test_unimpaired_profile_needs_no_netem_command():
    assert netem_command(PROFILES["lan"]) is None


def test_delay_profile_builds_a_netem_delay_command():
    command = netem_command(NetworkProfile("x", "x", delay_ms=25, loss_pct=0))
    assert command[:7] == ["tc", "qdisc", "replace", "dev", "lo", "root", "netem"]
    assert command[command.index("delay") + 1] == "25ms"
    assert "loss" not in command


def test_lossy_profile_adds_random_loss():
    command = netem_command(NetworkProfile("x", "x", delay_ms=25, loss_pct=1))
    assert command[command.index("loss") + 1] == "1%"


def test_netem_queue_is_large_enough_not_to_drop_packets_itself():
    # netem's default queue (1000 packets) silently tail-drops under bulk transfer.
    command = netem_command(PROFILES["wan"])
    assert int(command[command.index("limit") + 1]) >= 100_000


def echo_round_trip_ms() -> float:
    listener = socket.create_server(("127.0.0.1", 0))

    def serve():
        conn, _ = listener.accept()
        conn.sendall(conn.recv(4))
        conn.close()

    threading.Thread(target=serve, daemon=True).start()
    with socket.create_connection(listener.getsockname()) as s:
        start = perf_counter()
        s.sendall(b"ping")
        s.recv(4)
        elapsed = (perf_counter() - start) * 1e3
    listener.close()
    return elapsed


@needs_net_admin
def test_applied_delay_shows_up_in_a_tcp_round_trip_and_is_removed_afterwards():
    with netem.network(PROFILES["wan"]):                     # 25 ms each way
        assert 48 <= echo_round_trip_ms() <= 80
    assert echo_round_trip_ms() < 10


@needs_net_admin
def test_link_is_prepared_like_an_ethernet_path():
    with netem.network(PROFILES["lan"]):
        state = netem.link_state()
    assert state["mtu"] == 1500
    assert state["segmentation_offload"] is False


def test_default_profiles_leave_the_initial_congestion_window_alone():
    assert "initcwnd" not in netem.route_command(PROFILES["wan"])


def test_tuned_profile_raises_the_initial_congestion_and_receive_windows():
    command = netem.route_command(PROFILES["wan-iw30"])
    assert command[command.index("initcwnd") + 1] == "30"
    assert command[command.index("initrwnd") + 1] == "30"


@needs_net_admin
def test_raised_initial_window_is_applied_and_then_reset():
    with netem.network(PROFILES["wan-iw30"]):
        assert netem.link_state()["initcwnd"] == 30
    assert netem.link_state()["initcwnd"] is None


def test_congestion_window_of_a_new_connection_is_the_kernel_initial_window():
    listener = socket.create_server(("127.0.0.1", 0))
    with socket.create_connection(listener.getsockname()) as s:
        assert netem.congestion_window(s) == 10          # Linux default, RFC 6928
    listener.close()


@needs_net_admin
def test_tuned_profile_really_raises_the_initial_window_of_new_connections():
    with netem.network(PROFILES["wan-iw30"]):
        listener = socket.create_server(("127.0.0.1", 0))
        with socket.create_connection(listener.getsockname()) as s:
            assert netem.congestion_window(s) == 30
        listener.close()
