"""Hash-linked ledger emulator API router for SAFER."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.user import User
from routers.deps import get_current_active_user
from schemas.ledger import LedgerTransactionResponse, LedgerVerificationResponse
from services.ledger import LedgerEmulator

router = APIRouter()


@router.get("/transactions", response_model=List[LedgerTransactionResponse])
async def list_transactions(
    evidence_id: Optional[str] = Query(None),
    case_id: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List ledger emulator transactions with optional filters."""
    ledger = LedgerEmulator(db)
    txs = await ledger.get_transactions(
        evidence_id=evidence_id, case_id=case_id, skip=skip, limit=limit
    )
    return [LedgerTransactionResponse.model_validate(tx) for tx in txs]


@router.get("/transactions/{transaction_id}", response_model=LedgerTransactionResponse)
async def get_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Retrieve a single ledger transaction by transaction ID."""
    ledger = LedgerEmulator(db)
    tx = await ledger.get_transaction(transaction_id)
    if not tx:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ledger transaction not found"
        )
    return LedgerTransactionResponse.model_validate(tx)


@router.get("/verify", response_model=LedgerVerificationResponse)
async def verify_ledger(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Verify hash linkage and block integrity across the entire ledger."""
    ledger = LedgerEmulator(db)
    result = await ledger.verify_chain()
    return LedgerVerificationResponse(**result)


@router.get("/stats")
async def ledger_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Return summary statistics for the ledger emulator."""
    ledger = LedgerEmulator(db)
    return await ledger.get_stats()
