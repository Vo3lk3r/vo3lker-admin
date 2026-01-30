import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Divider,
  Button
} from '@mui/material';
import AutoFixHighIcon from '@mui/icons-material/AutoFixHigh';
import HistoryIcon from '@mui/icons-material/History';
import { SciFiCard, SciFiHeader } from './SciFiComponents';
import { getNeuralStatus, applyNeuralProposal } from '../api';
import { NeuralStatus } from '../types';

const NeuralSynthesisWidget: React.FC = () => {
  const [status, setStatus] = useState<NeuralStatus | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchStatus = async () => {
    try {
      const response = await getNeuralStatus();
      setStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch neural status:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleApply = async (id: string) => {
    try {
      await applyNeuralProposal(id);
      fetchStatus();
    } catch (error) {
      console.error('Failed to apply proposal:', error);
    }
  };

  if (loading && !status) return <LinearProgress />;

  return (
    <SciFiCard sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <SciFiHeader
        title="NEURAL SYNTHESIS ENGINE"
        subtitle={`GEN ${status?.generation || 1}`}
      />

      <Box p={2} flexGrow={1} overflow="auto">
        <Box mb={2} display="flex" justifyContent="space-between" alignItems="center">
          <Typography variant="body2" color="textSecondary">GLOBAL INTELLIGENCE SCORE</Typography>
          <Typography variant="h6" color="primary" sx={{ fontFamily: 'Orbitron' }}>
            {(status?.global_intelligence_score || 0).toFixed(2)}
          </Typography>
        </Box>
        <LinearProgress
          variant="determinate"
          value={(status?.global_intelligence_score || 0) * 100}
          sx={{ mb: 3, height: 8, borderRadius: 4 }}
        />

        <Typography variant="subtitle2" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <AutoFixHighIcon fontSize="small" /> OPTIMIZATION PROPOSALS
        </Typography>

        <TableContainer component={Paper} sx={{ bgcolor: 'rgba(0,0,0,0.2)', mb: 3 }}>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell><Typography variant="caption">TARGET</Typography></TableCell>
                <TableCell><Typography variant="caption">ISSUE</Typography></TableCell>
                <TableCell><Typography variant="caption">CONFIDENCE</Typography></TableCell>
                <TableCell align="right"><Typography variant="caption">ACTION</Typography></TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {status?.active_proposals.filter(p => p.status === 'pending').map((p) => (
                <TableRow key={p.id}>
                  <TableCell><Typography variant="body2">{p.target}</Typography></TableCell>
                  <TableCell>
                    <Tooltip title={p.change}>
                      <Typography variant="body2" sx={{ cursor: 'help' }}>{p.issue}</Typography>
                    </Tooltip>
                  </TableCell>
                  <TableCell>
                    <Typography variant="body2" color="primary">{(p.confidence * 100).toFixed(0)}%</Typography>
                  </TableCell>
                  <TableCell align="right">
                    <Button
                      size="small"
                      variant="outlined"
                      onClick={() => handleApply(p.id)}
                      startIcon={<AutoFixHighIcon />}
                      sx={{ fontSize: '0.65rem' }}
                    >
                      APPLY
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
              {status?.active_proposals.filter(p => p.status === 'pending').length === 0 && (
                <TableRow>
                  <TableCell colSpan={4} align="center">
                    <Typography variant="body2" color="textSecondary">No pending optimizations</Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>

        <Typography variant="subtitle2" gutterBottom sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <HistoryIcon fontSize="small" /> EVOLUTION HISTORY
        </Typography>
        <List dense sx={{ bgcolor: 'rgba(0,0,0,0.1)', borderRadius: 1 }}>
          {(status?.history || []).slice(-5).reverse().map((h, i) => (
            <React.Fragment key={i}>
              <ListItem>
                <ListItemText
                  primary={h}
                  primaryTypographyProps={{ variant: 'caption', color: 'textSecondary' }}
                />
              </ListItem>
              {i < 4 && <Divider component="li" />}
            </React.Fragment>
          ))}
        </List>
      </Box>
    </SciFiCard>
  );
};

export default NeuralSynthesisWidget;
