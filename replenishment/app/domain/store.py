"""store table: store master (TDD section 13)."""
from dataclasses import dataclass
from app.domain.validators import clean_text

VALID_FORMATS = ("flagship", "standard", "express")

@dataclass
class Store:
    store_id: str   # unique store code (primary key)
    format: str     # flagship, standard or express
    region: str     # used for reporting

    def __post_init__(self) -> None:
        self.store_id = clean_text(self.store_id, "store_id")
        self.format = clean_text(self.format, "format").lower()
        self.region = clean_text(self.region, "region")
        if self.format not in VALID_FORMATS:
            raise ValueError(f"format must be one of {VALID_FORMATS}")