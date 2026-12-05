# Project ORBIT testbed image.
# python:3.15 is required: it is the first CPython whose ssl module can select TLS
# key-exchange groups (SSLContext.set_groups) and report the negotiated group and
# signature algorithms. The Debian 13 base ships OpenSSL 3.5, the first OpenSSL with
# ML-KEM (FIPS 203), ML-DSA (FIPS 204) and the X25519MLKEM768 hybrid group built in.
FROM python:3.15-slim

# iproute2 -> `tc netem` for delay/loss emulation; ethtool -> disable segmentation offload on lo.
RUN apt-get update \
    && apt-get install -y --no-install-recommends iproute2 ethtool \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --root-user-action=ignore -r /tmp/requirements.txt

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
WORKDIR /work
