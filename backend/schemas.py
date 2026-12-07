"""
Pydantic schemas for data validation and API response serialization.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


# ==========================================
# Member Schemas
# ==========================================

class MemberBase(BaseModel):
    member_code: str = Field(..., min_length=1, max_length=50, description="Unique member code (e.g., ARF-001)")
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the member")
    phone: Optional[str] = Field(None, max_length=20, description="Contact phone number (optional)")

    @field_validator("member_code")
    @classmethod
    def member_code_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Member code is required")
        return stripped

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Member name cannot be empty")
        return stripped


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    member_code: Optional[str] = Field(None, min_length=1, max_length=50)
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)

    @field_validator("member_code")
    @classmethod
    def validate_member_code_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Member code cannot be empty")
            return stripped
        return v

    @field_validator("name")
    @classmethod
    def validate_name_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Member name cannot be empty")
            return stripped
        return v


class MemberRemoveRequest(BaseModel):
    reason: str = Field(..., min_length=1, max_length=500, description="Reason for removing member")

    @field_validator("reason")
    @classmethod
    def reason_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Removal reason is required")
        return stripped


class MemberResponse(BaseModel):
    id: int
    member_code: Optional[str] = None
    name: str
    phone: Optional[str] = None
    status: str = "Active"
    removal_reason: Optional[str] = None
    removed_at: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# Contribution Schemas
# ==========================================

VALID_MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


class ContributionBase(BaseModel):
    member_id: int = Field(..., gt=0, description="ID of the member")
    month: str = Field(..., description="Month of contribution (e.g., November)")
    amount: float = Field(..., gt=0, description="Contribution amount must be greater than 0")
    payment_date: str = Field(..., min_length=4, max_length=20, description="Payment date in YYYY-MM-DD format")
    payment_mode: Optional[str] = Field("UPI / Online", max_length=50, description="Payment mode (UPI, GPay, Bank Transfer, Cash)")
    transaction_id: Optional[str] = Field(None, max_length=100, description="UPI reference, Bill number, or Receipt ID")

    @field_validator("month")
    @classmethod
    def validate_month(cls, v: str) -> str:
        clean = v.strip().capitalize()
        if clean not in VALID_MONTHS:
            raise ValueError(f"Month must be one of: {', '.join(VALID_MONTHS)}")
        return clean

    @field_validator("payment_date")
    @classmethod
    def validate_payment_date(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Payment date is required")
        try:
            datetime.strptime(stripped, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Payment date must be a valid date in YYYY-MM-DD format")
        return stripped


class ContributionCreate(ContributionBase):
    pass


class ContributionUpdate(BaseModel):
    member_id: Optional[int] = Field(None, gt=0)
    month: Optional[str] = None
    amount: Optional[float] = Field(None, gt=0)
    payment_date: Optional[str] = None
    payment_mode: Optional[str] = None
    transaction_id: Optional[str] = None

    @field_validator("month")
    @classmethod
    def validate_month_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            clean = v.strip().capitalize()
            if clean not in VALID_MONTHS:
                raise ValueError(f"Month must be one of: {', '.join(VALID_MONTHS)}")
            return clean
        return v

    @field_validator("payment_date")
    @classmethod
    def validate_payment_date_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            try:
                datetime.strptime(v.strip(), "%Y-%m-%d")
            except ValueError:
                raise ValueError("Payment date must be a valid date in YYYY-MM-DD format")
            return v.strip()
        return v


class ContributionResponse(BaseModel):
    id: int
    member_id: int
    member_name: str
    member_code: Optional[str] = None
    month: str
    year: int
    amount: float
    payment_date: str
    payment_mode: Optional[str] = "UPI / Online"
    transaction_id: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# Dashboard Schema
# ==========================================

class DashboardStats(BaseModel):
    total_members: int
    opening_balance: float = 0.0
    total_contributions: float
    total_other_income: float = 0.0
    total_varavu: float = 0.0
    total_selavu: float = 0.0
    current_balance: float = 0.0
    current_month_collection: float
    current_month_selavu: float = 0.0
    carried_forward: float = 0.0
    payments_recorded: int
    current_month_name: str


# ==========================================
# Other Income (Donations / Varavu) & Settings
# ==========================================

class OtherIncomeBase(BaseModel):
    donor_name: str = Field(..., min_length=1, max_length=120, description="Donor or source name")
    amount: float = Field(..., gt=0, description="Donation amount must be greater than 0")
    date: str = Field(..., min_length=4, max_length=20, description="Date in YYYY-MM-DD format")
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("donor_name")
    @classmethod
    def validate_donor(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Donor name is required")
        return stripped

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        stripped = v.strip()
        try:
            datetime.strptime(stripped, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be a valid date in YYYY-MM-DD format")
        return stripped


class OtherIncomeCreate(OtherIncomeBase):
    pass


class OtherIncomeUpdate(BaseModel):
    donor_name: Optional[str] = Field(None, min_length=1, max_length=120)
    amount: Optional[float] = Field(None, gt=0)
    date: Optional[str] = None
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("donor_name")
    @classmethod
    def validate_donor_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Donor name cannot be empty")
            return stripped
        return v

    @field_validator("date")
    @classmethod
    def validate_date_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            try:
                datetime.strptime(stripped, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Date must be a valid date in YYYY-MM-DD format")
            return stripped
        return v


class OtherIncomeResponse(BaseModel):
    id: int
    donor_name: str
    amount: float
    date: str
    month: str
    year: int
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class OpeningBalanceSetting(BaseModel):
    opening_balance: float = Field(..., description="Initial opening balance")


class MonthlyStatementRow(BaseModel):
    month: str
    month_number: int
    opening_balance: float
    varavu_contributions: float
    varavu_other_income: float
    total_varavu: float
    total_selavu: float
    closing_balance: float


class YearlyStatementRow(BaseModel):
    year: int
    opening_balance: float
    varavu_contributions: float
    varavu_other_income: float
    total_varavu: float
    total_selavu: float
    closing_balance: float


class StatementResponse(BaseModel):
    opening_balance: float
    selected_year: int
    available_years: list[int]
    monthly_summary: list[MonthlyStatementRow]
    yearly_summary: list[YearlyStatementRow]


# ==========================================
# Selavu (Money Given Out) Schemas
# ==========================================

VALID_SELAVU_REASONS = ["medical", "education", "emergency", "other"]


class SelavuBase(BaseModel):
    date: str = Field(..., min_length=4, max_length=20, description="Date in YYYY-MM-DD format")
    recipient_name: str = Field(..., min_length=1, max_length=120, description="Person who received help")
    phone: Optional[str] = Field(None, max_length=20)
    reason: str = Field(..., description="Reason: medical, education, emergency, or other")
    amount: float = Field(..., gt=0, description="Amount given out must be greater than 0")
    payment_mode: Optional[str] = Field("Cash", max_length=50)
    reference_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        stripped = v.strip()
        try:
            datetime.strptime(stripped, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be a valid date in YYYY-MM-DD format")
        return stripped

    @field_validator("recipient_name")
    @classmethod
    def validate_recipient(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Recipient name is required")
        return stripped

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        clean = v.strip().lower()
        if clean not in VALID_SELAVU_REASONS:
            raise ValueError(f"Reason must be one of: {', '.join(VALID_SELAVU_REASONS)}")
        return clean


class SelavuCreate(SelavuBase):
    pass


class SelavuUpdate(BaseModel):
    date: Optional[str] = None
    recipient_name: Optional[str] = Field(None, min_length=1, max_length=120)
    phone: Optional[str] = Field(None, max_length=20)
    reason: Optional[str] = None
    amount: Optional[float] = Field(None, gt=0)
    payment_mode: Optional[str] = Field(None, max_length=50)
    reference_number: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=500)

    @field_validator("date")
    @classmethod
    def validate_date_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            try:
                datetime.strptime(stripped, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Date must be a valid date in YYYY-MM-DD format")
            return stripped
        return v

    @field_validator("recipient_name")
    @classmethod
    def validate_recipient_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            stripped = v.strip()
            if not stripped:
                raise ValueError("Recipient name cannot be empty")
            return stripped
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason_if_present(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            clean = v.strip().lower()
            if clean not in VALID_SELAVU_REASONS:
                raise ValueError(f"Reason must be one of: {', '.join(VALID_SELAVU_REASONS)}")
            return clean
        return v


class SelavuResponse(BaseModel):
    id: int
    date: str
    month: str
    year: int
    recipient_name: str
    phone: Optional[str] = None
    reason: str
    amount: float
    payment_mode: Optional[str] = "Cash"
    reference_number: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SelavuSummary(BaseModel):
    total_selavu: float
    current_month_selavu: float
    current_month_name: str
    available_balance: float
    records_count: int

