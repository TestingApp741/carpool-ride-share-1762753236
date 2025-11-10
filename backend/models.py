from datetime import datetime
from enum import Enum
from typing import Optional

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    Time,
    DateTime,
    Float,
    Boolean,
    ForeignKey,
    Text,
    Enum as SqlEnum,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, validates

db = SQLAlchemy()


class UserRole(Enum):
    RIDER = "rider"
    DRIVER = "driver"
    ADMIN = "admin"


class BookingStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class MessageStatus(Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


class User(db.Model):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    name = Column(String(100), nullable=False)
    photo_url = Column(String(512), nullable=True)
    phone_number = Column(String(20), nullable=True)
    role = Column(SqlEnum(UserRole), nullable=False, default=UserRole.RIDER)
    vehicle_make = Column(String(50), nullable=True)
    vehicle_model = Column(String(50), nullable=True)
    vehicle_year = Column(Integer, nullable=True)
    vehicle_license_plate = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    rides_offered = relationship("Ride", back_populates="driver", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="rider", cascade="all, delete-orphan")
    messages_sent = relationship("Message", foreign_keys="Message.sender_id", back_populates="sender", cascade="all, delete-orphan")
    messages_received = relationship("Message", foreign_keys="Message.receiver_id", back_populates="receiver", cascade="all, delete-orphan")
    ratings_given = relationship("Rating", foreign_keys="Rating.rater_id", back_populates="rater", cascade="all, delete-orphan")
    ratings_received = relationship("Rating", foreign_keys="Rating.ratee_id", back_populates="ratee", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} email={self.email} role={self.role.value}>"

    @validates("email")
    def validate_email(self, key, address):
        if not address or "@" not in address:
            raise ValueError("Invalid email address")
        return address.lower()

    @validates("phone_number")
    def validate_phone(self, key, phone):
        if phone and not phone.isdigit():
            raise ValueError("Phone number must contain digits only")
        return phone


class Ride(db.Model):
    __tablename__ = "rides"
    __table_args__ = (
        Index("idx_rides_origin_destination_date", "origin", "destination", "date"),
    )

    id = Column(Integer, primary_key=True)
    driver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(100), nullable=False, index=True)
    destination = Column(String(100), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    time = Column(Time, nullable=False)
    available_seats = Column(Integer, nullable=False)
    price = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    driver = relationship("User", back_populates="rides_offered")
    bookings = relationship("Booking", back_populates="ride", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Ride id={self.id} driver_id={self.driver_id} {self.origin}->{self.destination} on {self.date} at {self.time}>"

    @validates("available_seats")
    def validate_seats(self, key, seats):
        if seats < 1:
            raise ValueError("Available seats must be at least 1")
        return seats

    @validates("price")
    def validate_price(self, key, price):
        if price is not None and price < 0:
            raise ValueError("Price cannot be negative")
        return price


class Booking(db.Model):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("ride_id", "rider_id", name="uq_ride_rider"),
    )

    id = Column(Integer, primary_key=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    rider_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(SqlEnum(BookingStatus), nullable=False, default=BookingStatus.PENDING)
    requested_seats = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    cancelled_at = Column(DateTime, nullable=True)

    ride = relationship("Ride", back_populates="bookings")
    rider = relationship("User", back_populates="bookings")

    def __repr__(self):
        return f"<Booking id={self.id} ride_id={self.ride_id} rider_id={self.rider_id} status={self.status.value}>"

    @validates("requested_seats")
    def validate_requested_seats(self, key, seats):
        if seats < 1:
            raise ValueError("Requested seats must be at least 1")
        return seats


class Message(db.Model):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=True, index=True)
    content = Column(Text, nullable=False)
    status = Column(SqlEnum(MessageStatus), nullable=False, default=MessageStatus.SENT)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    read_at = Column(DateTime, nullable=True)

    sender = relationship("User", foreign_keys=[sender_id], back_populates="messages_sent")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="messages_received")
    ride = relationship("Ride")

    def __repr__(self):
        return f"<Message id={self.id} from={self.sender_id} to={self.receiver_id} status={self.status.value}>"


class Rating(db.Model):
    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("rater_id", "ratee_id", "ride_id", name="uq_rating_rater_ratee_ride"),
    )

    id = Column(Integer, primary_key=True)
    rater_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ratee_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    ride_id = Column(Integer, ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)
    review = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    rater = relationship("User", foreign_keys=[rater_id], back_populates="ratings_given")
    ratee = relationship("User", foreign_keys=[ratee_id], back_populates="ratings_received")
    ride = relationship("Ride")

    def __repr__(self):
        return f"<Rating id={self.id} rater_id={self.rater_id} ratee_id={self.ratee_id} rating={self.rating}>"

    @validates("rating")
    def validate_rating(self, key, value):
        if not (1 <= value <= 5):
            raise ValueError("Rating must be between 1 and 5")
        return value