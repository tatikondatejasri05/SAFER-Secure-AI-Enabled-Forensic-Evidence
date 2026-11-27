import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Box,
  Divider,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
} from '@mui/material';
import DashboardIcon from '@mui/icons-material/Dashboard';
import FolderIcon from '@mui/icons-material/Folder';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import SearchIcon from '@mui/icons-material/Search';
import AccountBalanceIcon from '@mui/icons-material/AccountBalance';
import AssessmentIcon from '@mui/icons-material/Assessment';
import HistoryIcon from '@mui/icons-material/History';
import PeopleIcon from '@mui/icons-material/People';
import SecurityIcon from '@mui/icons-material/Security';
import { useAuth } from '../contexts/AuthContext';

export const DRAWER_WIDTH = 250;

interface SidebarProps {
  mobileOpen: boolean;
  onDrawerToggle: () => void;
}

const Sidebar: React.FC<SidebarProps> = ({ mobileOpen, onDrawerToggle }) => {
  const location = useLocation();
  const navigate = useNavigate();
  const { hasRole } = useAuth();

  const navItems = [
    { label: 'Dashboard', path: '/', icon: <DashboardIcon />, roles: null },
    { label: 'Cases', path: '/cases', icon: <FolderIcon />, roles: null },
    { label: 'Upload Evidence', path: '/evidence/upload', icon: <CloudUploadIcon />, roles: ['admin', 'lead_investigator', 'investigator'] },
    { label: 'Search Evidence', path: '/evidence/search', icon: <SearchIcon />, roles: null },
    { label: 'Ledger', path: '/ledger', icon: <AccountBalanceIcon />, roles: null },
    { label: 'Reports', path: '/reports', icon: <AssessmentIcon />, roles: null },
    { label: 'Audit Log', path: '/audit', icon: <HistoryIcon />, roles: ['admin', 'auditor'] },
    { label: 'User Management', path: '/users', icon: <PeopleIcon />, roles: ['admin'] },
  ];

  const drawerContent = (
    <Box sx={{ height: '100%', bgcolor: '#0f172a', color: '#f8fafc', display: 'flex', flexDirection: 'column' }}>
      <Toolbar sx={{ px: 2, gap: 1.5 }}>
        <SecurityIcon sx={{ color: '#38bdf8', fontSize: 28 }} />
        <Box>
          <Typography variant="h6" sx={{ fontWeight: 700, letterSpacing: 1, lineHeight: 1.1 }}>
            SAFER
          </Typography>
          <Typography variant="caption" sx={{ color: '#94a3b8' }}>
            Forensic Repository
          </Typography>
        </Box>
      </Toolbar>
      <Divider sx={{ borderColor: 'rgba(255,255,255,0.1)' }} />
      <List sx={{ flexGrow: 1, px: 1, py: 1.5 }}>
        {navItems
          .filter((item) => !item.roles || hasRole(...item.roles))
          .map((item) => {
            const active =
              item.path === '/'
                ? location.pathname === '/'
                : location.pathname.startsWith(item.path);
            return (
              <ListItem key={item.path} disablePadding sx={{ mb: 0.5 }}>
                <ListItemButton
                  selected={active}
                  onClick={() => {
                    navigate(item.path);
                    if (mobileOpen) onDrawerToggle();
                  }}
                  sx={{
                    borderRadius: 1.5,
                    color: active ? '#38bdf8' : '#cbd5e1',
                    bgcolor: active ? 'rgba(56, 189, 248, 0.12)' : 'transparent',
                    '&:hover': { bgcolor: 'rgba(255,255,255,0.06)' },
                  }}
                >
                  <ListItemIcon sx={{ color: 'inherit', minWidth: 40 }}>{item.icon}</ListItemIcon>
                  <ListItemText primary={item.label} primaryTypographyProps={{ fontSize: 14, fontWeight: active ? 600 : 400 }} />
                </ListItemButton>
              </ListItem>
            );
          })}
      </List>
      <Box sx={{ p: 2, borderTop: '1px solid rgba(255,255,255,0.08)' }}>
        <Typography variant="caption" sx={{ color: '#64748b', display: 'block' }}>
          SAFER Research Prototype
        </Typography>
        <Typography variant="caption" sx={{ color: '#475569' }}>
          SRM University-AP
        </Typography>
      </Box>
    </Box>
  );

  return (
    <Box component="nav" sx={{ width: { md: DRAWER_WIDTH }, flexShrink: { md: 0 } }}>
      <Drawer
        variant="temporary"
        open={mobileOpen}
        onClose={onDrawerToggle}
        ModalProps={{ keepMounted: true }}
        sx={{
          display: { xs: 'block', md: 'none' },
          '& .MuiDrawer-paper': { boxSizing: 'border-box', width: DRAWER_WIDTH },
        }}
      >
        {drawerContent}
      </Drawer>
      <Drawer
        variant="permanent"
        open
        sx={{
          display: { xs: 'none', md: 'block' },
          '& .MuiDrawer-paper': { boxSizing: 'border-box', width: DRAWER_WIDTH, borderRight: 'none' },
        }}
      >
        {drawerContent}
      </Drawer>
    </Box>
  );
};

export default Sidebar;
