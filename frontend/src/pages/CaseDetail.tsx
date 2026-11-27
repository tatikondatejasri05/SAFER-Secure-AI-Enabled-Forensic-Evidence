import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Tabs,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  Button,
  Breadcrumbs,
  Link,
  Grid,
  Skeleton,
  Alert,
  IconButton,
  Tooltip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Avatar,
  CircularProgress,
  Snackbar,
} from '@mui/material';
import {
  Visibility as ViewIcon,
  VerifiedUser as VerifyIcon,
  Download as DownloadIcon,
  Edit as EditIcon,
  PersonAdd as PersonAddIcon,
  NavigateNext as NavNextIcon,
  Inventory2 as EvidenceIcon,
  People as PeopleIcon,
  Timeline as TimelineIcon,
  CheckCircle as CheckIcon,
  Warning as WarningIcon,
  Description as FileIcon,
} from '@mui/icons-material';
import api from '../services/api';
import { useAuth } from '../contexts/AuthContext';
import { Case, Evidence, AssignedInvestigator, CustodyEvent } from '../types';

interface TabPanelProps {
  children: React.ReactNode;
  value: number;
  index: number;
}

const TabPanel: React.FC<TabPanelProps> = ({ children, value, index }) => (
  <Box role="tabpanel" hidden={value !== index} sx={{ pt: 2 }}>
    {value === index && children}
  </Box>
);

const STATUS_CONFIG: Record<string, { color: 'primary' | 'success' | 'default' | 'warning'; label: string }> = {
  open: { color: 'primary', label: 'Open' },
  active: { color: 'success', label: 'Active' },
  closed: { color: 'default', label: 'Closed' },
  archived: { color: 'warning', label: 'Archived' },
};

const formatFileSize = (bytes: number): string => {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1048576).toFixed(1)} MB`;
};

const CaseDetail: React.FC = () => {
  const { id: caseId } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { hasRole } = useAuth();

  const [caseData, setCaseData] = useState<Case | null>(null);
  const [evidence, setEvidence] = useState<Evidence[]>([]);
  const [custodyEvents, setCustodyEvents] = useState<CustodyEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tabValue, setTabValue] = useState(0);

  // Edit dialog state
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editForm, setEditForm] = useState({ case_name: '', category: '', description: '', status: '' });
  const [editing, setEditing] = useState(false);

  // Add investigator dialog state
  const [addInvDialogOpen, setAddInvDialogOpen] = useState(false);
  const [invUsername, setInvUsername] = useState('');
  const [invPermissions, setInvPermissions] = useState<string[]>(['read']);
  const [addingInv, setAddingInv] = useState(false);

  // Verify state
  const [verifying, setVerifying] = useState<string | null>(null);
  const [snackbar, setSnackbar] = useState<{ open: boolean; message: string; severity: 'success' | 'error' }>({
    open: false,
    message: '',
    severity: 'success',
  });

  const fetchCaseData = async () => {
    if (!caseId) return;
    try {
      setLoading(true);
      const [caseRes, evidenceRes, custodyRes] = await Promise.allSettled([
        api.get<Case>(`/cases/${caseId}`),
        api.get<Evidence[]>(`/cases/${caseId}/evidence`),
        api.get<CustodyEvent[]>(`/cases/${caseId}/custody-events`),
      ]);

      if (caseRes.status === 'fulfilled') setCaseData(caseRes.value.data);
      else throw new Error('Failed to load case');

      if (evidenceRes.status === 'fulfilled') setEvidence(evidenceRes.value.data);
      if (custodyRes.status === 'fulfilled') setCustodyEvents(custodyRes.value.data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load case details');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCaseData();
  }, [caseId]);

  const handleVerify = async (evidenceId: string) => {
    setVerifying(evidenceId);
    try {
      const res = await api.post(`/evidence/verify/${evidenceId}`);
      setSnackbar({
        open: true,
        message: res.data?.integrity_valid
          ? `Evidence ${evidenceId} integrity verified successfully`
          : `Evidence ${evidenceId} integrity check failed — possible tampering detected`,
        severity: res.data?.integrity_valid ? 'success' : 'error',
      });
      fetchCaseData();
    } catch (err: any) {
      setSnackbar({
        open: true,
        message: err.response?.data?.detail || 'Verification failed',
        severity: 'error',
      });
    } finally {
      setVerifying(null);
    }
  };

  const handleDownload = async (evidenceId: string, filename: string) => {
    try {
      const res = await api.get(`/evidence/download/${evidenceId}`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err: any) {
      setSnackbar({ open: true, message: 'Download failed', severity: 'error' });
    }
  };

  const handleEditCase = async () => {
    if (!caseId) return;
    setEditing(true);
    try {
      await api.put(`/cases/${caseId}`, editForm);
      setEditDialogOpen(false);
      fetchCaseData();
      setSnackbar({ open: true, message: 'Case updated successfully', severity: 'success' });
    } catch (err: any) {
      setSnackbar({ open: true, message: err.response?.data?.detail || 'Update failed', severity: 'error' });
    } finally {
      setEditing(false);
    }
  };

  const handleAddInvestigator = async () => {
    if (!caseId || !invUsername.trim()) return;
    setAddingInv(true);
    try {
      await api.post(`/cases/${caseId}/investigators`, {
        username: invUsername,
        permissions: invPermissions,
      });
      setAddInvDialogOpen(false);
      setInvUsername('');
      setInvPermissions(['read']);
      fetchCaseData();
      setSnackbar({ open: true, message: 'Investigator added successfully', severity: 'success' });
    } catch (err: any) {
      setSnackbar({ open: true, message: err.response?.data?.detail || 'Failed to add investigator', severity: 'error' });
    } finally {
      setAddingInv(false);
    }
  };

  const openEditDialog = () => {
    if (caseData) {
      setEditForm({
        case_name: caseData.case_name,
        category: caseData.category,
        description: caseData.description || '',
        status: caseData.status,
      });
      setEditDialogOpen(true);
    }
  };

  const canEdit = hasRole('admin', 'lead_investigator');

  if (loading) {
    return (
      <Box sx={{ p: 3 }}>
        <Skeleton width={300} height={32} sx={{ mb: 2 }} />
        <Skeleton variant="rectangular" height={200} sx={{ borderRadius: 2, mb: 2 }} />
        <Skeleton variant="rectangular" height={400} sx={{ borderRadius: 2 }} />
      </Box>
    );
  }

  if (error || !caseData) {
    return (
      <Box sx={{ p: 3 }}>
        <Alert severity="error">{error || 'Case not found'}</Alert>
        <Button sx={{ mt: 2 }} onClick={() => navigate('/cases')}>
          Back to Cases
        </Button>
      </Box>
    );
  }

  const statusConfig = STATUS_CONFIG[caseData.status] || { color: 'default', label: caseData.status };

  return (
    <Box sx={{ p: 3 }}>
      {/* Breadcrumb */}
      <Breadcrumbs separator={<NavNextIcon fontSize="small" />} sx={{ mb: 2 }}>
        <Link
          underline="hover"
          color="inherit"
          sx={{ cursor: 'pointer' }}
          onClick={() => navigate('/cases')}
        >
          Cases
        </Link>
        <Typography color="text.primary" fontWeight={600}>
          {caseData.case_id}
        </Typography>
      </Breadcrumbs>

      {/* Case Info Card */}
      <Card elevation={2} sx={{ borderRadius: 2, mb: 3 }}>
        <CardContent>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <Box>
              <Typography variant="h5" fontWeight={700} gutterBottom>
                {caseData.case_name}
              </Typography>
              <Grid container spacing={3} sx={{ mt: 0 }}>
                <Grid item>
                  <Typography variant="caption" color="text.secondary">Case ID</Typography>
                  <Typography fontFamily="monospace" fontWeight={600}>{caseData.case_id}</Typography>
                </Grid>
                <Grid item>
                  <Typography variant="caption" color="text.secondary">Category</Typography>
                  <Typography>{caseData.category}</Typography>
                </Grid>
                <Grid item>
                  <Typography variant="caption" color="text.secondary">Status</Typography>
                  <Box sx={{ mt: 0.5 }}>
                    <Chip label={statusConfig.label} size="small" color={statusConfig.color} />
                  </Box>
                </Grid>
                <Grid item>
                  <Typography variant="caption" color="text.secondary">Created At</Typography>
                  <Typography>{new Date(caseData.created_at).toLocaleString()}</Typography>
                </Grid>
                <Grid item>
                  <Typography variant="caption" color="text.secondary">Created By</Typography>
                  <Typography>{caseData.created_by}</Typography>
                </Grid>
              </Grid>
              {caseData.description && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="caption" color="text.secondary">Description</Typography>
                  <Typography variant="body2">{caseData.description}</Typography>
                </Box>
              )}
            </Box>
            {canEdit && (
              <Tooltip title="Edit Case">
                <IconButton onClick={openEditDialog} color="primary">
                  <EditIcon />
                </IconButton>
              </Tooltip>
            )}
          </Box>
        </CardContent>
      </Card>

      {/* Tabs */}
      <Card elevation={2} sx={{ borderRadius: 2 }}>
        <Tabs value={tabValue} onChange={(_, v) => setTabValue(v)} sx={{ borderBottom: 1, borderColor: 'divider', px: 2 }}>
          <Tab icon={<EvidenceIcon />} iconPosition="start" label={`Evidence (${evidence.length})`} />
          <Tab icon={<PeopleIcon />} iconPosition="start" label="Assigned Investigators" />
          <Tab icon={<TimelineIcon />} iconPosition="start" label={`Custody Events (${custodyEvents.length})`} />
        </Tabs>

        {/* Evidence Tab */}
        <TabPanel value={tabValue} index={0}>
          <Box sx={{ p: 2 }}>
            {evidence.length === 0 ? (
              <Box sx={{ py: 6, textAlign: 'center' }}>
                <FileIcon sx={{ fontSize: 48, color: 'grey.400', mb: 1 }} />
                <Typography color="text.secondary">No evidence items for this case</Typography>
                <Button variant="outlined" sx={{ mt: 2 }} onClick={() => navigate('/evidence/upload')}>
                  Upload Evidence
                </Button>
              </Box>
            ) : (
              <TableContainer component={Paper} variant="outlined">
                <Table size="small">
                  <TableHead>
                    <TableRow sx={{ bgcolor: 'grey.50' }}>
                      <TableCell sx={{ fontWeight: 700 }}>Evidence ID</TableCell>
                      <TableCell sx={{ fontWeight: 700 }}>Filename</TableCell>
                      <TableCell sx={{ fontWeight: 700 }}>Type</TableCell>
                      <TableCell sx={{ fontWeight: 700 }}>Size</TableCell>
                      <TableCell sx={{ fontWeight: 700 }}>Status</TableCell>
                      <TableCell sx={{ fontWeight: 700 }}>Acquired At</TableCell>
                      <TableCell sx={{ fontWeight: 700 }} align="center">Actions</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {evidence.map((ev) => (
                      <TableRow key={ev.evidence_id} hover>
                        <TableCell>
                          <Typography variant="body2" fontFamily="monospace" fontSize={12}>
                            {ev.evidence_id}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight={500}>{ev.filename}</Typography>
                        </TableCell>
                        <TableCell>
                          <Chip label={ev.file_type} size="small" variant="outlined" />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2">{formatFileSize(ev.file_size)}</Typography>
                        </TableCell>
                        <TableCell>
                          <Chip
                            icon={ev.integrity_status === 'verified' ? <CheckIcon /> : <WarningIcon />}
                            label={ev.status}
                            size="small"
                            color={ev.integrity_status === 'verified' ? 'success' : 'warning'}
                            variant="outlined"
                          />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" color="text.secondary">
                            {new Date(ev.acquired_at).toLocaleString()}
                          </Typography>
                        </TableCell>
                        <TableCell align="center">
                          <Tooltip title="View Details">
                            <IconButton size="small" color="primary">
                              <ViewIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Verify Integrity">
                            <IconButton
                              size="small"
                              color="success"
                              onClick={() => handleVerify(ev.evidence_id)}
                              disabled={verifying === ev.evidence_id}
                            >
                              {verifying === ev.evidence_id ? (
                                <CircularProgress size={18} />
                              ) : (
                                <VerifyIcon fontSize="small" />
                              )}
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Download">
                            <IconButton
                              size="small"
                              color="info"
                              onClick={() => handleDownload(ev.evidence_id, ev.filename)}
                            >
                              <DownloadIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            )}
          </Box>
        </TabPanel>

        {/* Assigned Investigators Tab */}
        <TabPanel value={tabValue} index={1}>
          <Box sx={{ p: 2 }}>
            {canEdit && (
              <Box sx={{ mb: 2, textAlign: 'right' }}>
                <Button
                  variant="outlined"
                  startIcon={<PersonAddIcon />}
                  onClick={() => setAddInvDialogOpen(true)}
                  size="small"
                >
                  Add Investigator
                </Button>
              </Box>
            )}
            {caseData.assigned_investigators && caseData.assigned_investigators.length > 0 ? (
              <List>
                {caseData.assigned_investigators.map((inv: AssignedInvestigator) => (
                  <ListItem key={inv.user_id} divider>
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: 'primary.main' }}>{inv.username[0]?.toUpperCase()}</Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={inv.username}
                      secondary={
                        <Box sx={{ display: 'flex', gap: 0.5, mt: 0.5, flexWrap: 'wrap' }}>
                          <Chip label={inv.role} size="small" color="primary" variant="outlined" />
                          {inv.permissions?.map((perm) => (
                            <Chip key={perm} label={perm} size="small" variant="outlined" />
                          ))}
                        </Box>
                      }
                    />
                    <Typography variant="caption" color="text.secondary">
                      {new Date(inv.assigned_at).toLocaleDateString()}
                    </Typography>
                  </ListItem>
                ))}
              </List>
            ) : (
              <Box sx={{ py: 6, textAlign: 'center' }}>
                <PeopleIcon sx={{ fontSize: 48, color: 'grey.400', mb: 1 }} />
                <Typography color="text.secondary">No investigators assigned to this case</Typography>
              </Box>
            )}
          </Box>
        </TabPanel>

        {/* Custody Events Tab */}
        <TabPanel value={tabValue} index={2}>
          <Box sx={{ p: 2 }}>
            {custodyEvents.length === 0 ? (
              <Box sx={{ py: 6, textAlign: 'center' }}>
                <TimelineIcon sx={{ fontSize: 48, color: 'grey.400', mb: 1 }} />
                <Typography color="text.secondary">No custody events recorded</Typography>
              </Box>
            ) : (
              <Box>
                {custodyEvents.map((event, index) => (
                  <Box
                    key={event.event_id}
                    sx={{
                      display: 'flex',
                      gap: 2,
                      mb: 2,
                      position: 'relative',
                      '&:not(:last-child)::before': {
                        content: '""',
                        position: 'absolute',
                        left: 15,
                        top: 40,
                        bottom: -16,
                        width: 2,
                        bgcolor: 'grey.300',
                      },
                    }}
                  >
                    <Box
                      sx={{
                        width: 32,
                        height: 32,
                        borderRadius: '50%',
                        bgcolor: index === 0 ? 'primary.main' : 'grey.300',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        flexShrink: 0,
                        mt: 0.5,
                      }}
                    >
                      <Typography variant="caption" color={index === 0 ? 'white' : 'text.secondary'} fontWeight={600}>
                        {custodyEvents.length - index}
                      </Typography>
                    </Box>
                    <Card variant="outlined" sx={{ flexGrow: 1, borderRadius: 2 }}>
                      <CardContent sx={{ py: 1.5, '&:last-child': { pb: 1.5 } }}>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Box>
                            <Chip label={event.action} size="small" color="primary" sx={{ mr: 1 }} />
                            <Typography variant="body2" component="span" fontWeight={500}>
                              by {event.actor}
                            </Typography>
                          </Box>
                          <Typography variant="caption" color="text.secondary">
                            {new Date(event.timestamp).toLocaleString()}
                          </Typography>
                        </Box>
                        {event.details && (
                          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                            {event.details}
                          </Typography>
                        )}
                        <Typography variant="caption" color="text.disabled" fontFamily="monospace">
                          Evidence: {event.evidence_id}
                        </Typography>
                      </CardContent>
                    </Card>
                  </Box>
                ))}
              </Box>
            )}
          </Box>
        </TabPanel>
      </Card>

      {/* Edit Case Dialog */}
      <Dialog open={editDialogOpen} onClose={() => setEditDialogOpen(false)} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: 2 } }}>
        <DialogTitle sx={{ fontWeight: 700 }}>Edit Case</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="Case Name"
            value={editForm.case_name}
            onChange={(e) => setEditForm({ ...editForm, case_name: e.target.value })}
            margin="normal"
          />
          <TextField
            fullWidth
            label="Category"
            value={editForm.category}
            onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
            margin="normal"
          />
          <FormControl fullWidth margin="normal">
            <InputLabel>Status</InputLabel>
            <Select value={editForm.status} label="Status" onChange={(e) => setEditForm({ ...editForm, status: e.target.value })}>
              <MenuItem value="open">Open</MenuItem>
              <MenuItem value="active">Active</MenuItem>
              <MenuItem value="closed">Closed</MenuItem>
              <MenuItem value="archived">Archived</MenuItem>
            </Select>
          </FormControl>
          <TextField
            fullWidth
            label="Description"
            value={editForm.description}
            onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
            margin="normal"
            multiline
            rows={3}
          />
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setEditDialogOpen(false)} disabled={editing}>Cancel</Button>
          <Button variant="contained" onClick={handleEditCase} disabled={editing}>
            {editing ? 'Saving...' : 'Save Changes'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Add Investigator Dialog */}
      <Dialog open={addInvDialogOpen} onClose={() => setAddInvDialogOpen(false)} maxWidth="sm" fullWidth PaperProps={{ sx: { borderRadius: 2 } }}>
        <DialogTitle sx={{ fontWeight: 700 }}>Add Investigator</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="Username"
            value={invUsername}
            onChange={(e) => setInvUsername(e.target.value)}
            margin="normal"
            autoFocus
          />
          <FormControl fullWidth margin="normal">
            <InputLabel>Permissions</InputLabel>
            <Select
              multiple
              value={invPermissions}
              label="Permissions"
              onChange={(e) => setInvPermissions(e.target.value as string[])}
              renderValue={(selected) => (
                <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                  {selected.map((val) => (
                    <Chip key={val} label={val} size="small" />
                  ))}
                </Box>
              )}
            >
              <MenuItem value="read">Read</MenuItem>
              <MenuItem value="write">Write</MenuItem>
              <MenuItem value="upload">Upload</MenuItem>
              <MenuItem value="verify">Verify</MenuItem>
              <MenuItem value="download">Download</MenuItem>
            </Select>
          </FormControl>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setAddInvDialogOpen(false)} disabled={addingInv}>Cancel</Button>
          <Button variant="contained" onClick={handleAddInvestigator} disabled={addingInv}>
            {addingInv ? 'Adding...' : 'Add Investigator'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Snackbar */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={5000}
        onClose={() => setSnackbar({ ...snackbar, open: false })}
      >
        <Alert severity={snackbar.severity} onClose={() => setSnackbar({ ...snackbar, open: false })} variant="filled">
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default CaseDetail;
