from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from typing import Optional

class NavFetchError(Exception):
    """Exception raised when fetching NAV fails."""
    pass

@dataclass
class NavResult:
    price: float
    trading_date: date
    updated_at: Optional[date] = None

class NavSourceAdapter(ABC):
    @abstractmethod
    def fetch(self, fund_name: str) -> NavResult:
        """Trả về NavResult(price, trading_date) hoặc raise NavFetchError."""
        pass
