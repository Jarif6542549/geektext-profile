from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


# ---------- Users ----------

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = None
    home_address: Optional[str] = Field(default=None, max_length=255)


class UserUpdate(BaseModel):
    """Every field is optional. Email is accepted by the model only so the
    endpoint can reject it with a clear 400 instead of silently ignoring it."""

    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    name: Optional[str] = Field(default=None, max_length=100)
    home_address: Optional[str] = Field(default=None, max_length=255)
    email: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    name: Optional[str]
    email: Optional[str]
    home_address: Optional[str]


# ---------- Credit cards ----------

def _luhn_valid(number: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(number)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


class CreditCardCreate(BaseModel):
    card_holder: str = Field(min_length=1, max_length=100)
    card_number: str
    expiration_month: int = Field(ge=1, le=12)
    expiration_year: int = Field(ge=2000, le=2100)
    cvv: str = Field(pattern=r"^\d{3,4}$")

    @field_validator("card_number")
    @classmethod
    def validate_number(cls, v: str) -> str:
        digits = v.replace(" ", "").replace("-", "")
        if not digits.isdigit() or not 13 <= len(digits) <= 19:
            raise ValueError("card number must be 13 to 19 digits")
        if not _luhn_valid(digits):
            raise ValueError("card number failed checksum validation")
        return digits

    @model_validator(mode="after")
    def not_expired(self):
        today = date.today()
        if (self.expiration_year, self.expiration_month) < (today.year, today.month):
            raise ValueError("card is expired")
        return self


class CreditCardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    card_holder: str
    last_four: str
    expiration_month: int
    expiration_year: int
