import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Grid,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import VerifiedIcon from '@mui/icons-material/Verified';
import ErrorOutlineIcon from '@mui/icons-material/ErrorOutline';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import LinkIcon from '@mui/icons-material/Link';
import api from '../services/api';
import { LedgerTransaction, LedgerVerification } from '../types';

const Ledger: React.FC = () => {
  const [transactions, setTransactions] = useState<LedgerTransaction[]>([]);
  const [verification, setVerification] = useState<LedgerVerification | null>(null);
  const [evidenceFilter, setEvidenceFilter] = useState('');
  const [caseFilter, setCaseFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [verifying, setVerifying] = useState(false);

  const fetchTransactions = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<LedgerTransaction[]>('/ledger/transactions', {
        params: {
          evidence_id: evidenceFilter || undefined,
          case_id: caseFilter || undefined,
        },
      });
      setTransactions(res.data);
    } finally {
      setLoading(false);
    }
  }, [evidenceFilter, caseFilter]);

  useEffect(() => {
    fetchTransactions();
  }, [fetchTransactions]);

  const handleVerifyChain = async () => {
    setVerifying(true);
    try {
      const res = await api.get<LedgerVerification>('/ledger/verify');
      setVerification(res.data);
    } finally {
      setVerifying(false);
    }
  };

  const copyHash = (hash: string) => {
    navigator.clipboard?.writeText(hash);
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, flexWrap: 'wrap', gap: 2 }}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Evidence Ledger
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Hash-linked tamper-evident transaction log (Local Ledger Emulator — not a distributed blockchain)
          </Typography>
        </Box>
        <Button
          variant="contained"
          color="primary"
          startIcon={verifying ? <CircularProgress size={18} color="inherit" /> : <VerifiedIcon />}
          onClick={handleVerifyChain}
          disabled={verifying}
        >
          Verify Ledger Chain
        </Button>
      </Box>

      {verification && (
        <Alert
          severity={verification.is_valid ? 'success' : 'error'}
          icon={verification.is_valid ? <VerifiedIcon /> : <ErrorOutlineIcon />}
          sx={{ mb: 3 }}
        >
          <strong>
            {verification.is_valid ? 'Chain Integrity Verified' : 'Tampering Detected in Ledger Chain'}
          </strong>{' '}
          — Verified {verification.verified_blocks} of {verification.total_blocks} block(s) in{' '}
          {verification.verification_time_ms} ms.
          {verification.errors.length > 0 && (
            <Box mt={1}>
              {verification.errors.map((err, i) => (
                <Typography key={i} variant="caption" display="block">
                  • {err}
                </Typography>
              ))}
            </Box>
          )}
        </Alert>
      )}

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                size="small"
                label="Filter by Evidence ID"
                placeholder="EVD0001"
                value={evidenceFilter}
                onChange={(e) => setEvidenceFilter(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <TextField
                fullWidth
                size="small"
                label="Filter by Case ID"
                placeholder="CASE001"
                value={caseFilter}
                onChange={(e) => setCaseFilter(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={4}>
              <Button variant="outlined" onClick={fetchTransactions}>
                Apply Filters
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {loading ? (
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 5 }}>
          <CircularProgress />
        </Box>
      ) : (
        <TableContainer component={Paper}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Block #</TableCell>
                <TableCell>Transaction ID</TableCell>
                <TableCell>Evidence</TableCell>
                <TableCell>Case</TableCell>
                <TableCell>Operation</TableCell>
                <TableCell>Actor</TableCell>
                <TableCell>Timestamp</TableCell>
                <TableCell>Previous Hash → Current Hash</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {transactions.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={8} align="center">
                    No ledger transactions recorded yet.
                  </TableCell>
                </TableRow>
              ) : (
                transactions.map((tx) => (
                  <TableRow key={tx.transaction_id} hover>
                    <TableCell>
                      <Chip label={`#${tx.block_number}`} size="small" color="primary" variant="outlined" />
                    </TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontWeight: 600 }}>
                      {tx.transaction_id}
                    </TableCell>
                    <TableCell>{tx.evidence_id_str || '-'}</TableCell>
                    <TableCell>{tx.case_id_str || '-'}</TableCell>
                    <TableCell>
                      <Chip label={tx.operation} size="small" color="info" />
                    </TableCell>
                    <TableCell>{tx.actor_id_str || '-'}</TableCell>
                    <TableCell>{new Date(tx.timestamp).toLocaleString()}</TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontSize: 12 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <span>{tx.previous_block_hash?.slice(0, 10)}…</span>
                        <LinkIcon fontSize="inherit" color="action" />
                        <span>{tx.current_block_hash.slice(0, 12)}…</span>
                        <Tooltip title="Copy full block hash">
                          <IconButton size="small" onClick={() => copyHash(tx.current_block_hash)}>
                            <ContentCopyIcon fontSize="inherit" />
                          </IconButton>
                        </Tooltip>
                      </Box>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Box>
  );
};

export default Ledger;
