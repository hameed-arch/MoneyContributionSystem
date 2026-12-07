"""
SQLAlchemy ORM models for Members and Contributions.
"""

from datetime import datetime,timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from database import Base


class Member(Base):
    """
    Member table: stores information about trust members.
    """
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    member_code = Column(String(50), unique=True, nullable=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    status = Column(String(20), nullable=False, default="Active", index=True)
    removal_reason = Column(String(500), nullable=True)
    removed_at = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # One-to-many relationship: A member can have multiple contributions.
    # Deleting a member also removes their contributions (cascade).
    contributions = relationship(
        "Contribution",
        back_populates="member",
        cascade="all, delete-orphan",
        order_by="desc(Contribution.created_at)"
    )


class Contribution(Base):
    """
    Contribution table: stores monthly payment records made by members.
    """
    __tablename__ = "contributions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True)
    month = Column(String(20), nullable=False, index=True)
    year = Column(Integer, nullable=False, index=True)
    amount = Column(Float, nullable=False)
    payment_date = Column(String(20), nullable=False)  # Stored as YYYY-MM-DD
    payment_mode = Column(String(50), nullable=True, default="UPI / Online")
    transaction_id = Column(String(100), nullable=True)  # Bill/Receipt No. or UPI Transaction ID
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    # Many-to-one relationship: Each contribution belongs to one member.
    member = relationship("Member", back_populates="contributions")


class Selavu(Base):
    """
    Selavu table: stores money given out (expenses / assistance) by Ar-Rauf Trust.
    """
    __tablename__ = "selavu"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    date = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    month = Column(String(20), nullable=False, index=True)
    year = Column(Integer, nullable=False, index=True)
    recipient_name = Column(String(120), nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    reason = Column(String(50), nullable=False, index=True)  # medical, education, emergency, other
    amount = Column(Float, nullable=False)
    payment_mode = Column(String(50), nullable=True, default="Cash")
    reference_number = Column(String(100), nullable=True)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class OtherIncome(Base):
    """
    OtherIncome table: stores non-member donations and miscellaneous Varavu.
    """
    __tablename__ = "other_incomes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    donor_name = Column(String(120), nullable=False, index=True)
    amount = Column(Float, nullable=False)
    date = Column(String(20), nullable=False, index=True)  # YYYY-MM-DD
    month = Column(String(20), nullable=False, index=True)
    year = Column(Integer, nullable=False, index=True)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


class TrustSettings(Base):
    """
    Key-value settings table for Ar-Rauf Trust (e.g., opening_balance).
    """
    __tablename__ = "trust_settings"

    key = Column(String(100), primary_key=True, index=True)
    value = Column(String(500), nullable=False, default="0")

