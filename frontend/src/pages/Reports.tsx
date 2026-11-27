import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Divider,
  FormControl,
  Grid,
  InputLabel,
  MenuItem,
  Paper,
  Select,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import PrintIcon from '@mui/icons-material/Print';
import AssessmentIcon from '@mui/icons-material/Assessment';
import api from '../services/api';
import { Case, CaseReport } from '../types';

const Reports: React.FC = () => {
  const [cases, setCases] = useState<Case[]>([]);
  const [selectedCase, setSelectedCase] = useState('');
  const [report, setReport] = useState<CaseReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.get<Case[]>('/cases/').then((res) => {
      setCases(res.data);
      if (res.data.length > 0) setSelectedCase(res.data[0].case_id);
    });
  }, []);

  const handleGenerate = async () => {
    if (!selectedCase) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.get<CaseReport>(`/analytics/reports/${selectedCase}`);
      setReport(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to generate case report');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3, flexWrap: 'wrap', gap: 2 }}>
        <Typography variant="h4" fontWeight={700}>
          Forensic Case Reports
        </Typography>
        {report && (
          <Button variant="outlined" startIcon={<PrintIcon />} onClick={() => window.print()}>
            Export as PDF / Print
          </Button>
        )}
      </Box>

      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} sm={8}>
              <FormControl fullWidth>
                <InputLabel>Select Investigation Case</InputLabel>
                <Select
                  value={selectedCase}
                  label="Select Investigation Case"
                  onChange={(e) => setSelectedCase(e.target.value)}
                >
                  {cases.map((c) => (
                    <MenuItem key={c.case_id} value={c.case_id}>
                      {c.case_id} — {c.case_name} ({c.category})
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={4}>
              <Button
                fullWidth
                variant="contained"
                size="large"
                startIcon={loading ? <CircularProgress size={18} color="inherit" /> : <AssessmentIcon />}
                onClick={handleGenerate}
                disabled={loading || !selectedCase}
              >
                Generate Report
              </Button>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {report && (
        <Paper sx={{ p: 4 }}>
          <Alert severity="info" sx={{ mb: 3 }}>
            <strong>Research Prototype Disclaimer:</strong> This report is system-generated. AI predictions are investigative aids and do not constitute legal proof or establish admissibility.
          </Alert>

          <Typography variant="h5" fontWeight={700} gutterBottom>
            {report.case.case_id}: {report.case.case_name}
          </Typography>
          <Typography variant="body2" color="text.secondary" gutterBottom>
            Category: {report.case.category} | Status: {report.case.status.toUpperCase()} | Generated at:{' '}
            {new Date(report.generated_at).toLocaleString()}
          </Typography>
          <Typography variant="body1" sx={{ mt: 1, mb: 3 }}>
            {report.case.description}
          </Typography>

          <Grid container spacing={2} sx={{ mb: 3 }}>
            <Grid item xs={6} sm={3}>
              <Card variant="outlined"><CardContent>
                <Typography variant="caption" color="text.secondary">Total Evidence</Typography>
                <Typography variant="h5" fontWeight={700}>{report.integrity_summary.total_evidence}</Typography>
              </CardContent></Card>
            </Grid>
            <Grid item xs={6} sm={3}>
              <Card variant="outlined"><CardContent>
                <Typography variant="caption" color="text.secondary">Checks Passed</Typography>
                <Typography variant="h5" fontWeight={700} color="success.main">
                  {report.integrity_summary.verification_checks_passed}
                </Typography>
              </CardContent></Card>
            </Grid>
            <Grid item xs={6} sm={3}>
              <Card variant="outlined"><CardContent>
                <Typography variant="caption" color="text.secondary">Integrity Alerts</Typography>
                <Typography variant="h5" fontWeight={700} color="error.main">
                  {report.integrity_summary.verification_alerts}
                </Typography>
              </CardContent></Card>
            </Grid>
            <Grid item xs={6} sm={3}>
              <Card variant="outlined"><CardContent>
                <Typography variant="caption" color="text.secondary">Ledger Entries</Typography>
                <Typography variant="h5" fontWeight={700}>{report.integrity_summary.ledger_entries}</Typography>
              </CardContent></Card>
            </Grid>
          </Grid>

          <Divider sx={{ my: 3 }} />
          <Typography variant="h6" fontWeight={600} gutterBottom>Evidence Inventory</Typography>
          <TableContainer sx={{ mb: 3 }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Filename</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>SHA-256</TableCell>
                  <TableCell>Acquired</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {report.evidence_list.map((ev: any) => (
                  <TableRow key={ev.evidence_id}>
                    <TableCell>{ev.evidence_id}</TableCell>
                    <TableCell>{ev.filename}</TableCell>
                    <TableCell>{ev.file_type}</TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontSize: 12 }}>{ev.sha256_hash}</TableCell>
                    <TableCell>{new Date(ev.acquisition_time).toLocaleString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>

          <Typography variant="h6" fontWeight={600} gutterBottom>AI Analysis Results</Typography>
          <TableContainer sx={{ mb: 3 }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Evidence ID</TableCell>
                  <TableCell>Predicted Category</TableCell>
                  <TableCell>Confidence</TableCell>
                  <TableCell>Keywords</TableCell>
                  <TableCell>Review Status</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {report.ai_results.map((ai: any, idx: number) => (
                  <TableRow key={idx}>
                    <TableCell>{ai.evidence_id}</TableCell>
                    <TableCell><Chip label={ai.predicted_category} size="small" /></TableCell>
                    <TableCell>{((ai.confidence || 0) * 100).toFixed(1)}%</TableCell>
                    <TableCell>{ai.keywords}</TableCell>
                    <TableCell>{ai.human_review_status}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>

          <Typography variant="h6" fontWeight={600} gutterBottom>Chain of Custody Events</Typography>
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Event ID</TableCell>
                  <TableCell>Action</TableCell>
                  <TableCell>Details</TableCell>
                  <TableCell>Timestamp</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {report.custody_chain.map((c: any) => (
                  <TableRow key={c.event_id}>
                    <TableCell>{c.event_id}</TableCell>
                    <TableCell><Chip label={c.action} size="small" variant="outlined" /></TableCell>
                    <TableCell>{c.details}</TableCell>
                    <TableCell>{new Date(c.timestamp).toLocaleString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        </Paper>
      )}
    </Box>
  );
};

export default Reports;
