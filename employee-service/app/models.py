from sqlalchemy import Column, BigInteger, String, DateTime, func
from .database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=False)
    position = Column(String(100), nullable=False)
    created_at = Column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )
