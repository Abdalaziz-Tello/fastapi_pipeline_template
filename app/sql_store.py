"""Database storage with SQLAlchemy. Used when DATABASE_URL is set."""
from sqlalchemy import Boolean, Float, Integer, String, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

from app.schemas import Item, ItemCreate, ItemUpdate


class Base(DeclarativeBase):
    pass


class ItemRow(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    price: Mapped[float] = mapped_column(Float)
    in_stock: Mapped[bool] = mapped_column(Boolean, default=True)


def normalize_url(url: str) -> str:
    """Accept the usual postgresql:// form and use the psycopg 3 driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def _to_item(row: ItemRow) -> Item:
    return Item(
        id=row.id,
        name=row.name,
        description=row.description,
        price=row.price,
        in_stock=row.in_stock,
    )


class SqlItemStore:
    """Same methods as the in-memory ItemStore, but data survives restarts."""

    def __init__(self, url: str) -> None:
        url = normalize_url(url)
        if url in ("sqlite://", "sqlite:///:memory:"):
            # One shared connection, so an in-memory SQLite database (used in tests) is not lost.
            self.engine = create_engine(
                url, connect_args={"check_same_thread": False}, poolclass=StaticPool
            )
        else:
            self.engine = create_engine(url, pool_pre_ping=True)
        # Creates the "items" table on startup if it does not exist yet (no migrations needed).
        Base.metadata.create_all(self.engine)

    def list(self) -> list[Item]:
        with Session(self.engine) as session:
            rows = session.scalars(select(ItemRow).order_by(ItemRow.id)).all()
            return [_to_item(row) for row in rows]

    def get(self, item_id: int) -> Item | None:
        with Session(self.engine) as session:
            row = session.get(ItemRow, item_id)
            return _to_item(row) if row else None

    def create(self, data: ItemCreate) -> Item:
        with Session(self.engine) as session:
            row = ItemRow(**data.model_dump())
            session.add(row)
            session.commit()
            session.refresh(row)
            return _to_item(row)

    def update(self, item_id: int, data: ItemUpdate) -> Item | None:
        with Session(self.engine) as session:
            row = session.get(ItemRow, item_id)
            if row is None:
                return None
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(row, field, value)
            session.commit()
            session.refresh(row)
            return _to_item(row)

    def delete(self, item_id: int) -> bool:
        with Session(self.engine) as session:
            row = session.get(ItemRow, item_id)
            if row is None:
                return False
            session.delete(row)
            session.commit()
            return True

    def clear(self) -> None:
        with Session(self.engine) as session:
            session.execute(delete(ItemRow))
            session.commit()
