"""Import every model so SQLAlchemy registers them with Base.metadata."""

from models.user import User  # noqa: F401
from models.case import Case, CaseAssignment  # noqa: F401
from models.evidence import Evidence, EvidenceMetadata, AIResult  # noqa: F401
from models.ledger import LedgerTransaction  # noqa: F401
from models.audit import CustodyLog, RetrievalLog, AuditLog  # noqa: F401
