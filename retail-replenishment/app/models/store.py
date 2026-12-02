
from dataclasses import dataclass


@dataclass
class Store:
    store_id: str
    format: str
    region: str

    def __post_init__(self):
        if not self.store_id.strip():
            raise ValueError("Store ID cannot be empty")

        if not self.format.strip():
            raise ValueError("Store format cannot be empty")

        if not self.region.strip():
            raise ValueError("Store region cannot be empty")
