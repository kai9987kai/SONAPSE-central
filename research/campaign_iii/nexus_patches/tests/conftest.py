import os

# Unit tests use unreachable URLs on purpose; skip the production network backoff.
os.environ.setdefault("NEXUS_NETWORK_WAITS", "")
