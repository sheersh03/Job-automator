from .dummy_adapter import DummyDiscoveryAdapter
from .remotive_adapter import RemotiveDiscoveryAdapter

DISCOVERY_ADAPTERS = {
    "dummy": DummyDiscoveryAdapter(),
    "remotive": RemotiveDiscoveryAdapter(),
}
