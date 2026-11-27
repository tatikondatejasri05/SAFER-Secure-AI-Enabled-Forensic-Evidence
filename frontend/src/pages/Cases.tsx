import React, { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Button,
  Card,
  CardContent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  TextField,
  InputAdornment,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  MenuItem,
  Select,
  FormControl,
  InputLabel,
  Skeleton,
  Alert,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  Add as AddIcon,
  Search as SearchIcon,
  Visibility as ViewIcon,
  FolderOpen as FolderIcon,
  FilterList as FilterIcon,
} from '@mui/icons-material';
import api from '../services/api';
import { useAuth } from '../contexts/AuthContext';
import { Case } from '../types';

const STATUS_CONFIG: Record<string, { color: 'primary' | 'success' | 'default' | 'warning'; label: string }> = {
  open: { color: 'primary', label: 'Open' },
  active: { color: 'success', label: 'Active' },
  closed: { color: 'default', label: 'Closed' },
  archived: { color: 'warning', label: 'Archived' },
};

const CATEGORIES = [
  'Cybercrime',
  'Fraud',
  'Homicide',
  'Theft',
  'Drug Trafficking',
  'Digital Forensics',
  'Financial Crime',
  'Network Intrusion',
  'Other',
];

const Cases: React.FC = () => {
  const navigate = useNavigate();
  const { hasRole } = useAuth();

  const [cases, setCases] = useState<Case[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [createDialogOpen, setCreateDialogOpen] = useState(false);

  // Create case form state
  const [newCase, setNewCase] = useState({
    case_name: '',
    category: '',
    description: '',
  });
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const fetchCases = async () => {
    try {
      setLoading(true);
      const response = await api.get<Case[]>('/cases');
      setCases(response.data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load cases');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCases();
  }, []);

  const filteredCases = useMemo(() => {
    return cases.filter((c) => {
      const matchesSearch =
        !searchQuery ||
        c.case_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.case_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
        c.category.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesStatus = statusFilter === 'all' || c.status === statusFilter;
      return matchesSearch && matchesStatus;
    });
  }, [cases, searchQuery, statusFilter]);

  const handleCreateCase = async () => {
    if (!newCase.case_name.trim() || !newCase.category) {
      setCreateError('Case name and category are required');
      return;
    }
    setCreating(true);
    setCreateError(null);
    try {
      await api.post('/cases', newCase);
      setCreateDialogOpen(false);
      setNewCase({ case_name: '', category: '', description: '' });
      fetchCases();
    } catch (err: any) {
      setCreateError(err.response?.data?.detail || 'Failed to create case');
    } finally {
      setCreating(false);
    }
  };

  const canCreateCase = hasRole('admin', 'lead_investigator');

  return (
    <Box sx={{ p: 3 }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Investigation Cases
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Manage and track forensic investigation cases
          </Typography>
        </Box>
        {canCreateCase && (
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setCreateDialogOpen(true)}
            sx={{
              borderRadius: 2,
              textTransform: 'none',
              fontWeight: 600,
              px: 3,
            }}
          >
            New Case
          </Button>
        )}
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {/* Search & Filter Bar */}
      <Card elevation={1} sx={{ mb: 3, borderRadius: 2 }}>
        <CardContent sx={{ display: 'flex', gap: 2, alignItems: 'center', py: 2, '&:last-child': { pb: 2 } }}>
          <TextField
            size="small"
            placeholder="Search cases by name, ID, or category..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            sx={{ flexGrow: 1 }}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon color="action" />
                </InputAdornment>
              ),
            }}
          />
          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>
              <FilterIcon sx={{ fontSize: 16, mr: 0.5, verticalAlign: 'middle' }} />
              Status
            </InputLabel>
            <Select value={statusFilter} label="Status" onChange={(e) => setStatusFilter(e.target.value)}>
              <MenuItem value="all">All Status</MenuItem>
              <MenuItem value="open">Open</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="closed">Closed</MenuItem>
              <MenuItem value="archived">Archived</MenuItem>
            </Select>
          </FormControl>
        </CardContent>
      </Card>

      {/* Cases Table */}
      <Card elevation={2} sx={{ borderRadius: 2 }}>
        <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: 2 }}>
          <Table>
            <TableHead>
              <TableRow sx={{ bgcolor: 'grey.50' }}>
                <TableCell sx={{ fontWeight: 700 }}>Case ID</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Case Name</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Category</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Status</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Created At</TableCell>
                <TableCell sx={{ fontWeight: 700 }} align="center">
                  Actions
                </TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loading ? (
                [...Array(5)].map((_, i) => (
                  <TableRow key={i}>
                    {[...Array(6)].map((__, j) => (
                      <TableCell key={j}>
                        <Skeleton />
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              ) : filteredCases.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} align="center" sx={{ py: 6 }}>
                    <FolderIcon sx={{ fontSize: 48, color: 'grey.400', mb: 1 }} />
                    <Typography color="text.secondary">
                      {searchQuery || statusFilter !== 'all'
                        ? 'No cases match your search criteria'
                        : 'No investigation cases found'}
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                filteredCases.map((caseItem) => {
                  const statusConfig = STATUS_CONFIG[caseItem.status] || { color: 'default', label: caseItem.status };
                  return (
                    <TableRow
                      key={caseItem.case_id}
                      hover
                      sx={{ cursor: 'pointer' }}
                      onClick={() => navigate(`/cases/${caseItem.case_id}`)}
                    >
                      <TableCell>
                        <Typography variant="body2" fontFamily="monospace" fontWeight={600}>
                          {caseItem.case_id}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography fontWeight={500}>{caseItem.case_name}</Typography>
                      </TableCell>
                      <TableCell>
                        <Chip label={caseItem.category} size="small" variant="outlined" />
                      </TableCell>
                      <TableCell>
                        <Chip label={statusConfig.label} size="small" color={statusConfig.color} />
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2" color="text.secondary">
                          {new Date(caseItem.created_at).toLocaleDateString()}
                        </Typography>
                      </TableCell>
                      <TableCell align="center">
                        <Tooltip title="View Case">
                          <IconButton
                            size="small"
                            color="primary"
                            onClick={(e) => {
                              e.stopPropagation();
                              navigate(`/cases/${caseItem.case_id}`);
                            }}
                          >
                            <ViewIcon />
                          </IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      {/* Create Case Dialog */}
      <Dialog
        open={createDialogOpen}
        onClose={() => setCreateDialogOpen(false)}
        maxWidth="sm"
        fullWidth
        PaperProps={{ sx: { borderRadius: 2 } }}
      >
        <DialogTitle sx={{ fontWeight: 700 }}>Create New Case</DialogTitle>
        <DialogContent>
          {createError && (
            <Alert severity="error" sx={{ mb: 2, mt: 1 }}>
              {createError}
            </Alert>
          )}
          <TextField
            fullWidth
            label="Case Name"
            value={newCase.case_name}
            onChange={(e) => setNewCase({ ...newCase, case_name: e.target.value })}
            margin="normal"
            required
            autoFocus
          />
          <FormControl fullWidth margin="normal" required>
            <InputLabel>Category</InputLabel>
            <Select
              value={newCase.category}
              label="Category"
              onChange={(e) => setNewCase({ ...newCase, category: e.target.value })}
            >
              {CATEGORIES.map((cat) => (
                <MenuItem key={cat} value={cat}>
                  {cat}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          <TextField
            fullWidth
            label="Description"
            value={newCase.description}
            onChange={(e) => setNewCase({ ...newCase, description: e.target.value })}
            margin="normal"
            multiline
            rows={3}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setCreateDialogOpen(false)} disabled={creating}>
            Cancel
          </Button>
          <Button variant="contained" onClick={handleCreateCase} disabled={creating}>
            {creating ? 'Creating...' : 'Create Case'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default Cases;
