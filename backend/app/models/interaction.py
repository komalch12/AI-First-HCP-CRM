import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.models.base import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hcp_id = Column(UUID(as_uuid=True), ForeignKey("hcps.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True)
    
    type = Column(String(50), nullable=False, index=True)  # Call, Email, In-Person, Virtual, Scientific Exchange
    status = Column(String(20), default="Completed", nullable=False, index=True)  # Planned, Completed, Cancelled
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    summary = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)  # Deeper notes/scientific transcripts

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now(), 
        nullable=False
    )

    # Relationships
    hcp = relationship("HCP", back_populates="interactions")
    user = relationship("User", back_populates="interactions")
    product = relationship("Product", back_populates="interactions")
    attachments = relationship("Attachment", back_populates="interaction", cascade="all, delete-orphan")
