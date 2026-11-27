import React, { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  FormControl,
  Grid,
  InputLabel,
  LinearProgress,
  MenuItem,
  Paper,
  Select,
  Slider,
  Tab,
  Tabs,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';
import VerifiedUserIcon from '@mui/icons-material/VerifiedUser';
import WarningAmberIcon from '@mui/icons-material/WarningAmber';
import PsychologyIcon from '@mui/icons-material/Psychology';
import api from '../services/api';
import { Case, SearchResult, SemanticSearchResponse } from '../types';

const EXAMPLE_QUERIES = [
  'Find documents related to suspicious financial transactions',
  'Retrieve evidence associated with unauthorized login attempts',
  'Find phishing emails linked to CASE003',
  'Stolen identity documents and fraudulent KYC records',
];

const EvidenceSearch: React.FC = () => {
  const [tab, setTab] = useState(0);
  const [cases, setCases] = useState<Case[]>([]);

  // Semantic search state
  const [query, setQuery] = useState('');
  const [caseFilter, setCaseFilter] = useState('');
  const [topK, setTopK] = useState<number>(10);
  const [semanticResults, setSemanticResults] = useState<SearchResult[]>([]);
  const [searchTimeMs, setSearchTimeMs] = useState<number | null>(null);
  const [semanticLoading, setSemanticLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Keyword search state
  const [keyword, setKeyword] = useState('');
  const [kwCaseFilter, setKwCaseFilter] = useState('');
  const [fileTypeFilter, setFileTypeFilter] = useState('');
  const [kwResults, setKwResults] = useState<SearchResult[]>([]);
  const [kwLoading, setKwLoading] = useState(false);

  useEffect(() => {
    api.get<Case[]>('/cases/').then((res) => setCases(res.data)).catch(() => {});
  }, []);

  const handleSemanticSearch = async (overrideQuery?: string) => {
    const q = (overrideQuery ?? query).trim();
    if (!q) return;
    setError(null);
    setSemanticLoading(true);
    try {
      const res = await api.post<SemanticSearchResponse>('/search/semantic', {
        query: q,
        case_id: caseFilter || null,
        top_k: topK,
      });
      setSemanticResults(res.data.results);
      setSearchTimeMs(res.data.search_time_ms);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Semantic search failed');
    } finally {
      setSemanticLoading(false);
    }
  };

  const handleKeywordSearch = async () => {
    if (!keyword.trim()) return;
    setError(null);
    setKwLoading(true);
    try {
      const res = await api.get<SearchResult[]>('/search/keyword', {
        params: {
          keyword: keyword.trim(),
          case_id: kwCaseFilter || undefined,
          file_type: fileTypeFilter || undefined,
        },
      });
      setKwResults(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Keyword search failed');
    } finally {
      setKwLoading(false);
    }
  };

  return (
    <Box>
      <Typography variant="h4" fontWeight={700} gutterBottom>
        Intelligent Evidence Retrieval
      </Typography>
      <Typography variant="body2" color="text.secondary" mb={3}>
        AI-powered semantic similarity search (Sentence-BERT + FAISS) and keyword baseline. Similarity scores are investigative aids, not proof of authenticity.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Paper sx={{ mb: 3 }}>
        <Tabs value={tab} onChange={(_, v) => setTab(v)}>
          <Tab icon={<PsychologyIcon />} iconPosition="start" label="Semantic Search (AI)" />
          <Tab icon={<SearchIcon />} iconPosition="start" label="Keyword Search (Baseline)" />
        </Tabs>
      </Paper>

      {tab === 0 && (
        <Box>
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={8}>
                  <TextField
                    fullWidth
                    label="Natural-language forensic query"
                    placeholder="Search evidence using natural language..."
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleSemanticSearch()}
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <FormControl fullWidth size="small">
                    <InputLabel>Case Filter</InputLabel>
                    <Select
                      value={caseFilter}
                      label="Case Filter"
                      onChange={(e) => setCaseFilter(e.target.value)}
                    >
                      <MenuItem value="">All Authorized</MenuItem>
                      {cases.map((c) => (
                        <MenuItem key={c.case_id} value={c.case_id}>
                          {c.case_id}
                        </MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} md={2}>
                  <Button
                    fullWidth
                    variant="contained"
                    size="large"
                    startIcon={semanticLoading ? <CircularProgress size={18} color="inherit" /> : <SearchIcon />}
                    onClick={() => handleSemanticSearch()}
                    disabled={semanticLoading || !query.trim()}
                  >
                    Search
                  </Button>
                </Grid>
                <Grid item xs={12} md={4}>
                  <Typography variant="caption" color="text.secondary">
                    Top-K Results: {topK}
                  </Typography>
                  <Slider
                    value={topK}
                    min={1}
                    max={25}
                    onChange={(_, v) => setTopK(v as number)}
                    size="small"
                  />
                </Grid>
                <Grid item xs={12} md={8}>
                  <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                    {EXAMPLE_QUERIES.map((eq) => (
                      <Chip
                        key={eq}
                        label={eq}
                        size="small"
                        variant="outlined"
                        clickable
                        onClick={() => {
                          setQuery(eq);
                          handleSemanticSearch(eq);
                        }}
                      />
                    ))}
                  </Box>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          {searchTimeMs !== null && (
            <Typography variant="body2" color="text.secondary" mb={2}>
              Found <strong>{semanticResults.length}</strong> authorized result(s) in{' '}
              <strong>{searchTimeMs} ms</strong>
            </Typography>
          )}

          <Grid container spacing={2}>
            {semanticResults.map((res) => (
              <Grid item xs={12} md={6} key={res.evidence_id}>
                <Card variant="outlined">
                  <CardContent>
                    <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                      <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                        <Chip label={res.evidence_id} color="primary" size="small" />
                        <Chip label={res.case_id} variant="outlined" size="small" />
                        {res.category && <Chip label={res.category} color="secondary" size="small" />}
                      </Box>
                      {res.integrity_verified ? (
                        <Chip icon={<VerifiedUserIcon />} label="Hash Registered" color="success" size="small" />
                      ) : (
                        <Chip icon={<WarningAmberIcon />} label="Unverified" color="warning" size="small" />
                      )}
                    </Box>
                    <Typography variant="subtitle1" fontWeight={600}>
                      {res.filename}
                    </Typography>
                    <Typography variant="caption" color="text.secondary" display="block" mb={1.5}>
                      Acquired: {new Date(res.acquisition_time).toLocaleString()}
                    </Typography>
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                      <Typography variant="caption" sx={{ minWidth: 110 }}>
                        Similarity: {(res.similarity_score * 100).toFixed(1)}%
                      </Typography>
                      <LinearProgress
                        variant="determinate"
                        value={Math.min(100, Math.max(0, res.similarity_score * 100))}
                        sx={{ flexGrow: 1, height: 8, borderRadius: 4 }}
                      />
                    </Box>
                  </CardContent>
                </Card>
              </Grid>
            ))}
          </Grid>
        </Box>
      )}

      {tab === 1 && (
        <Box>
          <Card sx={{ mb: 3 }}>
            <CardContent>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={5}>
                  <TextField
                    fullWidth
                    label="Keyword"
                    placeholder="Enter exact keyword (e.g., wire transfer, SSH, phishing)"
                    value={keyword}
                    onChange={(e) => setKeyword(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleKeywordSearch()}
                  />
                </Grid>
                <Grid item xs={12} md={3}>
                  <FormControl fullWidth size="small">
                    <InputLabel>Case Filter</InputLabel>
                    <Select
                      value={kwCaseFilter}
                      label="Case Filter"
                      onChange={(e) => setKwCaseFilter(e.target.value)}
                    >
                      <MenuItem value="">All</MenuItem>
                      {cases.map((c) => (
                        <MenuItem key={c.case_id} value={c.case_id}>
                          {c.case_id}
                        </MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>
                <Grid item xs={12} md={2}>
                  <TextField
                    fullWidth
                    size="small"
                    label="File Type"
                    placeholder="pdf, txt, csv"
                    value={fileTypeFilter}
                    onChange={(e) => setFileTypeFilter(e.target.value)}
                  />
                </Grid>
                <Grid item xs={12} md={2}>
                  <Button
                    fullWidth
                    variant="contained"
                    size="large"
                    onClick={handleKeywordSearch}
                    disabled={kwLoading || !keyword.trim()}
                  >
                    Search
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>

          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Evidence ID</TableCell>
                  <TableCell>Case ID</TableCell>
                  <TableCell>Filename</TableCell>
                  <TableCell>Category</TableCell>
                  <TableCell>Acquisition Time</TableCell>
                  <TableCell>Integrity</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {kwResults.length === 0 ? (
                  <TableRow>
                    <TableCell colSpan={6} align="center">
                      No keyword matches found.
                    </TableCell>
                  </TableRow>
                ) : (
                  kwResults.map((row) => (
                    <TableRow key={row.evidence_id}>
                      <TableCell>{row.evidence_id}</TableCell>
                      <TableCell>{row.case_id}</TableCell>
                      <TableCell>{row.filename}</TableCell>
                      <TableCell>{row.category || 'Unclassified'}</TableCell>
                      <TableCell>{new Date(row.acquisition_time).toLocaleString()}</TableCell>
                      <TableCell>
                        <Chip
                          size="small"
                          label={row.integrity_verified ? 'Verified' : 'Unverified'}
                          color={row.integrity_verified ? 'success' : 'warning'}
                        />
                      </TableCell>
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </TableContainer>
        </Box>
      )}
    </Box>
  );
};

export default EvidenceSearch;
