import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  Alert,
} from '@mui/material';
import {
  Cases as CasesIcon,
  Inventory2 as EvidenceIcon,
  EnhancedEncryption as EncryptedIcon,
  Psychology as AIIcon,
  VerifiedUser as IntegrityIcon,
  Warning as AlertIcon,
  Refresh as RefreshIcon,
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import api from '../services/api';
import { DashboardData, CustodyEvent } from '../types';

const STAT_CARDS = [
  { key: 'total_cases', label: 'Total Cases', icon: CasesIcon, color: '#1565c0' },
  { key: 'total_evidence', label: 'Total Evidence', icon: EvidenceIcon, color: '#2e7d32' },
  { key: 'encrypted_objects', label: 'Encrypted Objects', icon: EncryptedIcon, color: '#7b1fa2' },
  { key: 'ai_classified', label: 'AI Classified', icon: AIIcon, color: '#e65100' },
  { key: 'integrity_passed', label: 'Integrity Passed', icon: IntegrityIcon, color: '#00838f' },
  { key: 'integrity_alerts', label: 'Integrity Alerts', icon: AlertIcon, color: '#c62828' },
] as const;

const PIE_COLORS = ['#1565c0', '#2e7d32', '#e65100', '#7b1fa2', '#00838f', '#c62828', '#f9a825', '#4e342e'];

const STATUS_COLORS: Record<string, string> = {
  open: '#1565c0',
  active: '#2e7d32',
  closed: '#757575',
  archived: '#e65100',
};

const Dashboard: React.FC = () => {
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [timelineData, setTimelineData] = useState<any[]>([]);
  const [categoryData, setCategoryData] = useState<any[]>([]);
  const [integrityData, setIntegrityData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [dashRes, timelineRes, categoryRes, integrityRes] = await Promise.allSettled([
        api.get<DashboardData>('/analytics/dashboard'),
        api.get('/analytics/evidence-timeline'),
        api.get('/analytics/category-distribution'),
        api.get('/analytics/integrity-stats'),
      ]);

      if (dashRes.status === 'fulfilled') setDashboardData(dashRes.value.data);
      if (timelineRes.status === 'fulfilled') setTimelineData(timelineRes.value.data);
      if (categoryRes.status === 'fulfilled') setCategoryData(categoryRes.value.data);
      if (integrityRes.status === 'fulfilled') setIntegrityData(integrityRes.value.data);

      setError(null);
    } catch (err: any) {
      setError('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [fetchData]);

  // Stat cards renderer
  const renderStatCards = () => (
    <Grid container spacing={3}>
      {STAT_CARDS.map((stat) => {
        const IconComponent = stat.icon;
        const value = dashboardData ? (dashboardData as any)[stat.key] : 0;
        return (
          <Grid item xs={12} sm={6} md={4} lg={2} key={stat.key}>
            <Card
              elevation={2}
              sx={{
                borderRadius: 2,
                borderTop: `4px solid ${stat.color}`,
                transition: 'transform 0.2s, box-shadow 0.2s',
                '&:hover': { transform: 'translateY(-2px)', boxShadow: 6 },
              }}
            >
              <CardContent sx={{ textAlign: 'center', py: 3 }}>
                {loading ? (
                  <>
                    <Skeleton variant="circular" width={48} height={48} sx={{ mx: 'auto', mb: 1 }} />
                    <Skeleton width="60%" sx={{ mx: 'auto' }} />
                    <Skeleton width="80%" sx={{ mx: 'auto' }} />
                  </>
                ) : (
                  <>
                    <Box
                      sx={{
                        width: 48,
                        height: 48,
                        borderRadius: '50%',
                        bgcolor: `${stat.color}15`,
                        display: 'inline-flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        mb: 1,
                      }}
                    >
                      <IconComponent sx={{ fontSize: 28, color: stat.color }} />
                    </Box>
                    <Typography variant="h4" fontWeight={700} sx={{ color: stat.color }}>
                      {value ?? 0}
                    </Typography>
                    <Typography variant="body2" color="text.secondary" fontWeight={500}>
                      {stat.label}
                    </Typography>
                  </>
                )}
              </CardContent>
            </Card>
          </Grid>
        );
      })}
    </Grid>
  );

  // Charts renderer
  const renderCharts = () => (
    <Grid container spacing={3} sx={{ mt: 1 }}>
      {/* Evidence Timeline */}
      <Grid item xs={12} md={6}>
        <Card elevation={2} sx={{ borderRadius: 2 }}>
          <CardContent>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Evidence Upload Timeline
            </Typography>
            {loading ? (
              <Skeleton variant="rectangular" height={300} sx={{ borderRadius: 1 }} />
            ) : timelineData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={timelineData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="count"
                    stroke="#1565c0"
                    strokeWidth={2}
                    dot={{ fill: '#1565c0' }}
                    name="Uploads"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography color="text.secondary">No timeline data available</Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      </Grid>

      {/* Category Distribution */}
      <Grid item xs={12} md={6}>
        <Card elevation={2} sx={{ borderRadius: 2 }}>
          <CardContent>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Evidence Categories
            </Typography>
            {loading ? (
              <Skeleton variant="rectangular" height={300} sx={{ borderRadius: 1 }} />
            ) : categoryData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={categoryData}
                    cx="50%"
                    cy="50%"
                    outerRadius={100}
                    dataKey="count"
                    nameKey="category"
                    label={({ category, percent }) => `${category} (${(percent * 100).toFixed(0)}%)`}
                  >
                    {categoryData.map((_: any, index: number) => (
                      <Cell key={index} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography color="text.secondary">No category data available</Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      </Grid>

      {/* Case Status Distribution */}
      <Grid item xs={12} md={6}>
        <Card elevation={2} sx={{ borderRadius: 2 }}>
          <CardContent>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Case Status Distribution
            </Typography>
            {loading ? (
              <Skeleton variant="rectangular" height={300} sx={{ borderRadius: 1 }} />
            ) : dashboardData?.case_status_distribution && dashboardData.case_status_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={dashboardData.case_status_distribution}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="status" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Cases" radius={[4, 4, 0, 0]}>
                    {dashboardData.case_status_distribution.map((entry, index) => (
                      <Cell key={index} fill={STATUS_COLORS[entry.status] || PIE_COLORS[index % PIE_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography color="text.secondary">No case data available</Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      </Grid>

      {/* Integrity Verification Outcomes */}
      <Grid item xs={12} md={6}>
        <Card elevation={2} sx={{ borderRadius: 2 }}>
          <CardContent>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Integrity Verification Outcomes
            </Typography>
            {loading ? (
              <Skeleton variant="rectangular" height={300} sx={{ borderRadius: 1 }} />
            ) : integrityData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={integrityData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Area type="monotone" dataKey="passed" stackId="1" stroke="#2e7d32" fill="#2e7d3240" name="Passed" />
                  <Area type="monotone" dataKey="failed" stackId="1" stroke="#c62828" fill="#c6282840" name="Failed" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <Box sx={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography color="text.secondary">No integrity data available</Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  );

  // Recent custody events
  const renderCustodyEvents = () => (
    <Card elevation={2} sx={{ borderRadius: 2, mt: 3 }}>
      <CardContent>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Typography variant="h6" fontWeight={600}>
            Recent Custody Events
          </Typography>
          <Chip
            icon={<RefreshIcon />}
            label="Auto-refresh: 30s"
            size="small"
            variant="outlined"
            color="primary"
          />
        </Box>
        {loading ? (
          <Box>
            {[...Array(5)].map((_, i) => (
              <Skeleton key={i} height={48} sx={{ mb: 0.5 }} />
            ))}
          </Box>
        ) : dashboardData?.recent_custody_events && dashboardData.recent_custody_events.length > 0 ? (
          <TableContainer component={Paper} variant="outlined">
            <Table size="small">
              <TableHead>
                <TableRow sx={{ bgcolor: 'grey.50' }}>
                  <TableCell sx={{ fontWeight: 600 }}>Event ID</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Evidence ID</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Case ID</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Action</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Actor</TableCell>
                  <TableCell sx={{ fontWeight: 600 }}>Timestamp</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {dashboardData.recent_custody_events.map((event: CustodyEvent) => (
                  <TableRow key={event.event_id} hover>
                    <TableCell>
                      <Typography variant="body2" fontFamily="monospace" fontSize={12}>
                        {event.event_id}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" fontFamily="monospace" fontSize={12}>
                        {event.evidence_id}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography variant="body2" fontFamily="monospace" fontSize={12}>
                        {event.case_id}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip label={event.action} size="small" color="primary" variant="outlined" />
                    </TableCell>
                    <TableCell>{event.actor}</TableCell>
                    <TableCell>
                      <Typography variant="body2" color="text.secondary">
                        {new Date(event.timestamp).toLocaleString()}
                      </Typography>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        ) : (
          <Box sx={{ py: 4, textAlign: 'center' }}>
            <Typography color="text.secondary">No recent custody events</Typography>
          </Box>
        )}
      </CardContent>
    </Card>
  );

  return (
    <Box sx={{ p: 3 }}>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" fontWeight={700}>
          Dashboard
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Real-time overview of the forensic evidence repository
        </Typography>
      </Box>

      {error && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      {renderStatCards()}
      {renderCharts()}
      {renderCustodyEvents()}
    </Box>
  );
};

export default Dashboard;
