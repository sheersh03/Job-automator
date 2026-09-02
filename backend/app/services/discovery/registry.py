from .dummy_adapter import DummyDiscoveryAdapter
from .remotive_adapter import RemotiveDiscoveryAdapter
from .adzuna_adapter import AdzunaDiscoveryAdapter
from .himalayas_adapter import HimalayasDiscoveryAdapter
from .ats_adapter import AtsDiscoveryAdapter
from .braintrust_adapter import BraintrustDiscoveryAdapter

DISCOVERY_ADAPTERS = {
    "dummy": DummyDiscoveryAdapter(),
    "remotive": RemotiveDiscoveryAdapter(),
    "adzuna": AdzunaDiscoveryAdapter(),
    "himalayas": HimalayasDiscoveryAdapter(),
    "ats": AtsDiscoveryAdapter(),
    "braintrust": BraintrustDiscoveryAdapter(),
}
