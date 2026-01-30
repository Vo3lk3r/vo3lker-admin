import React, { useEffect, useState } from 'react';
import { Box, List, ListItemButton, ListItemIcon, ListItemText, Typography } from '@mui/material';
import DashboardIcon from '@mui/icons-material/Dashboard';
import CodeIcon from '@mui/icons-material/Code';
import WarningIcon from '@mui/icons-material/Warning';
import RateReviewIcon from '@mui/icons-material/RateReview';
import PeopleIcon from '@mui/icons-material/People';
import AssignmentIcon from '@mui/icons-material/Assignment';
import TimelineIcon from '@mui/icons-material/Timeline';
import MemoryIcon from '@mui/icons-material/Memory';
import StorefrontIcon from '@mui/icons-material/Storefront';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { SciFiContainer, SF_COLORS } from './SciFiComponents';
import api from '../api';

const NAV_ITEMS = [
  { path: '/', label: 'WALLBOARD', icon: <DashboardIcon /> },
  { path: '/operator', label: 'OPERATOR', icon: <CodeIcon /> },
  { path: '/incident', label: 'INCIDENT', icon: <WarningIcon /> },
  { path: '/review', label: 'REVIEW', icon: <RateReviewIcon /> },
  { path: '/agents', label: 'AGENTS', icon: <PeopleIcon /> },
  { path: '/tasks', label: 'TASKS', icon: <AssignmentIcon /> },
  { path: '/marketplace', label: 'MARKETPLACE', icon: <StorefrontIcon /> },
  { path: '/memory', label: 'MEMORY', icon: <MemoryIcon /> },
  { path: '/traces', label: 'TRACES', icon: <TimelineIcon /> },
];

const Layout: React.FC = () => {
  const location = useLocation();
  const [sysStatus, setSysStatus] = useState({ cpu: 0, ram: 0 });

  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const res = await api.get('/system/status');
        setSysStatus({
          cpu: res.data.cpu_percent,
          ram: res.data.ram_percent
        });
      } catch (e) {
        console.error("Sys status fetch failed", e);
      }
    };

    // Initial fetch
    fetchStatus();

    // Real-time polling
    const interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, []);

  return (
    <SciFiContainer>
      <Box sx={{ display: 'flex', height: '100vh' }}>
        {/* SIDEBAR NAVIGATION */}
        <Box sx={{
          width: 240,
          borderRight: `1px solid ${SF_COLORS.border}`,
          bgcolor: 'rgba(2, 6, 23, 0.8)',
          backdropFilter: 'blur(10px)',
          display: 'flex',
          flexDirection: 'column',
          zIndex: 10
        }}>
          <Box sx={{ p: 3, borderBottom: `1px solid ${SF_COLORS.border}` }}>
            <Typography variant="h6" sx={{
              fontFamily: '"Share Tech Mono", monospace',
              color: SF_COLORS.gold,
              textShadow: `0 0 10px ${SF_COLORS.gold}`,
              letterSpacing: '0.1em'
            }}>
              VO3LK3R<br />CMD_CENTER
            </Typography>
            <Typography variant="caption" sx={{ color: SF_COLORS.text, opacity: 0.7 }}>
              v3.0.0 // ONLINE
            </Typography>
          </Box>

          <List sx={{ mt: 2 }}>
            {NAV_ITEMS.map((item) => {
              const active = location.pathname === item.path;
              return (
                <Link to={item.path} key={item.path} style={{ textDecoration: 'none', color: 'inherit' }}>
                  <ListItemButton sx={{
                    mb: 1,
                    mx: 1,
                    border: active ? `1px solid ${SF_COLORS.cyan}` : '1px solid transparent',
                    bgcolor: active ? `${SF_COLORS.cyan}10` : 'transparent',
                    clipPath: 'polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px)',
                    '&:hover': {
                      bgcolor: `${SF_COLORS.cyan}05`,
                      border: `1px solid ${SF_COLORS.cyan}50`
                    }
                  }}>
                    <ListItemIcon sx={{
                      color: active ? SF_COLORS.cyan : SF_COLORS.text,
                      minWidth: 40
                    }}>
                      {item.icon}
                    </ListItemIcon>
                    <ListItemText
                      primary={item.label}
                      primaryTypographyProps={{
                        fontFamily: '"Share Tech Mono", monospace',
                        color: active ? SF_COLORS.cyan : SF_COLORS.text,
                        fontWeight: active ? 'bold' : 'normal'
                      }}
                    />
                    {active && <Box sx={{ width: 4, height: 4, bgcolor: SF_COLORS.cyan, borderRadius: '50%', boxShadow: `0 0 5px ${SF_COLORS.cyan}` }} />}
                  </ListItemButton>
                </Link>
              );
            })}
          </List>

          <Box sx={{ mt: 'auto', p: 2, borderTop: `1px solid ${SF_COLORS.border}` }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
              <Typography variant="caption" sx={{ color: SF_COLORS.text }}>CPU</Typography>
              <Typography variant="caption" sx={{ color: SF_COLORS.cyan }}>{sysStatus.cpu}%</Typography>
            </Box>
            <Box sx={{ width: '100%', height: 2, bgcolor: `${SF_COLORS.cyan}20` }}>
              <Box sx={{ width: `${sysStatus.cpu}%`, height: '100%', bgcolor: SF_COLORS.cyan, transition: 'width 0.5s ease-out' }} />
            </Box>

            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, mt: 1 }}>
              <Typography variant="caption" sx={{ color: SF_COLORS.text }}>MEM</Typography>
              <Typography variant="caption" sx={{ color: SF_COLORS.blue }}>{sysStatus.ram}%</Typography>
            </Box>
            <Box sx={{ width: '100%', height: 2, bgcolor: `${SF_COLORS.blue}20` }}>
              <Box sx={{ width: `${sysStatus.ram}%`, height: '100%', bgcolor: SF_COLORS.blue, transition: 'width 0.5s ease-out' }} />
            </Box>
          </Box>
        </Box>

        {/* MAIN CONTENT AREA */}
        <Box component="main" sx={{
          flexGrow: 1,
          p: 3,
          overflow: 'auto',
          position: 'relative',
          display: 'flex',
          flexDirection: 'column'
        }}>
          {/* Top Bar Decoration - Hide on Dashboard to avoid duplication */}
          {location.pathname !== '/' && (
            <Box sx={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              mb: 3,
              borderBottom: `1px solid ${SF_COLORS.border}`,
              pb: 1
            }}>
              <Typography variant="h5" sx={{
                fontFamily: '"Share Tech Mono", monospace',
                color: SF_COLORS.text,
                textTransform: 'uppercase'
              }}>
                {NAV_ITEMS.find(i => i.path === location.pathname)?.label || 'SYSTEM'}
              </Typography>
              <Box sx={{ display: 'flex', gap: 2 }}>
                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.cyan }}>
                  NET: SECURE
                </Typography>
                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>
                  {new Date().toISOString().split('T')[0]}
                </Typography>
              </Box>
            </Box>
          )}

          <Outlet />
        </Box>
      </Box>
    </SciFiContainer>
  );
};

export default Layout;
