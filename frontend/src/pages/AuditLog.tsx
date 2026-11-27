import React, { useCallback, useEffect, useState } from 'react';
import {
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Grid,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import api from '../services/api';
import { AuditLog as AuditLogEntry } from '../types';

const AuditLog: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogEntry[]>([]);
  const [activityFilter, setActivityFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<AuditLogEntry[]>('/audit/logs', {
        params: { activity: activityFilter || undefined, limit: 150 },
      });
      setLogs(res.data);
    } finally {
      setLoading(false);
    }
  }, [activityFilter]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const activityColor = (act: string): 'primary' | 'success' | 'warning' | 'info' => {
    if (act.includes('LOGIN')) return 'info';
    if (act.includes('UPLOAD') || act.includes('CREATED')) return 'success';
    if (act.includes('VERIFY')) return 'warning';
    return 'primary';
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" fontWeight={700}>
          System Audit Log
        </Typography>
        <Button variant="outlined" startIcon={<RefreshIcon />} onClick={fetchLogs}>
          Refresh
        </Button>
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={6}>
              <TextField
                fullWidth
                size="small"
                label="Filter by Activity"
                placeholder="e.g., LOGIN, EVIDENCE_UPLOADED, SEMANTIC_SEARCH"
                value={activityFilter}
                onChange={(e) => setActivityFilter(e.target.value)}
              />
            </Grid>
            <Grid item xs={12} sm={3}>
              <Button variant="contained" onClick={fetchLogs}>
                Filter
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
                <TableCell>Event ID</TableCell>
                <TableCell>Actor ID</TableCell>
                <TableCell>Activity</TableCell>
                <TableCell>Details</TableCell>
                <TableCell>IP Address</TableCell>
                <TableCell>Timestamp</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {logs.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} align="center">
                    No audit records found.
                  </TableCell>
                </TableRow>
              ) : (
                logs.map((log) => (
                  <TableRow key={log.event_id} hover>
                    <TableCell sx={{ fontFamily: 'monospace' }}>{log.event_id}</TableCell>
                    <TableCell>{log.actor_id ?? '-'}</TableCell>
                    <TableCell>
                      <Chip label={log.activity} size="small" color={activityColor(log.activity)} />
                    </TableCell>
                    <TableCell>{log.details}</TableCell>
                    <TableCell>{log.ip_address || '-'}</TableCell>
                    <TableCell>{new Date(log.timestamp).toLocaleString()}</TableCell>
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

export default AuditLog;
