from sqlalchemy import Column, DateTime, Float, ForeignKey, Index, MetaData, String, Table, func

metadata = MetaData()

t_users = Table(
    "users",
    metadata,
    Column("id", String(255), primary_key=True),
    Column("name", String(255), nullable=False),
    Column("email", String(255), nullable=False, unique=True),
    Column("created_at", DateTime, server_default=func.now(), nullable=False),
    Column("tier", String(50), nullable=False),
)

t_transactions = Table(
    "transactions",
    metadata,
    Column("id", String(255), primary_key=True),
    Column("amount", Float, nullable=False),
    Column("amount_base", Float, nullable=False),
    Column("user_id", String(255), ForeignKey("users.id"), nullable=False),
    Column("timestamp", DateTime, nullable=False),
    Column("currency", String(50), nullable=False),
    Column("status", String(50), nullable=False),
    Column("created_at", DateTime, nullable=False, server_default=func.now()),
)

t_ingest_results = Table(
    "ingest_results",
    metadata,
    Column("id", String(255), primary_key=True),
    Column("source", String(255), nullable=False),
    Column("total_records", Float, nullable=False),
    Column("successful_records", Float, nullable=False),
    Column("failed_records", Float, nullable=False),
    Column("errors", String(255), nullable=True),
    Column("timestamp", DateTime, nullable=False),
    Column("created_at", DateTime, nullable=False, server_default=func.now()),
)

Index("idx_transactions_timestamp", t_transactions.c.timestamp)
Index("idx_transactions_user_id", t_transactions.c.user_id)
Index("idx_users_tier", t_users.c.tier)
Index("idx_transactions_status", t_transactions.c.status)
