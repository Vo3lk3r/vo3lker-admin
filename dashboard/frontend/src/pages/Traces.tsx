import React, { useEffect, useState } from 'react';
import { Box, Typography, Table, TableBody, TableCell, TableContainer, TableHead, TableRow } from '@mui/material';
import { getRecentTraces } from '../api';
import { Trace } from '../types';
import { SF_COLORS, GlassPanel } from '../components/SciFiComponents';

const Traces: React.FC = () => {
  const [traces, setTraces] = useState<Trace[]>([]);

  const fetchTraces = async () => {
    try {
      const response = await getRecentTraces();
      setTraces(response.data);
    } catch (error) {
      console.error('Failed to fetch traces', error);
    }
  };

  useEffect(() => {
    fetchTraces();
    const interval = setInterval(fetchTraces, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <Box sx={{ height: '100%', overflow: 'auto', p: 1 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 3, borderBottom: `1px solid ${SF_COLORS.border}`, pb: 2 }}>
        <Typography variant="h4" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.cyan }}>
          TELEMETRY // TRACE_LOGS
        </Typography>
        <Box sx={{ ml: 'auto' }}>
          <Typography variant="caption" color={SF_COLORS.cyan}>COUNT: {traces.length}</Typography>
        </Box>
      </Box>

      <GlassPanel sx={{ p: 0, overflow: 'hidden' }}>
        <TableContainer component={Box} sx={{ maxHeight: 'calc(100vh - 200px)' }}>
          <Table stickyHeader size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ bgcolor: `${SF_COLORS.bgDeep}`, color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>TRACE_ID</TableCell>
                <TableCell sx={{ bgcolor: `${SF_COLORS.bgDeep}`, color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>OPERATION</TableCell>
                <TableCell sx={{ bgcolor: `${SF_COLORS.bgDeep}`, color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>DURATION</TableCell>
                <TableCell sx={{ bgcolor: `${SF_COLORS.bgDeep}`, color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>STATUS</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {traces.map((trace) => (
                <TableRow
                  key={trace.span_id}
                  sx={{
                    '&:hover': { bgcolor: `${SF_COLORS.cyan}10` },
                    borderBottom: `1px solid ${SF_COLORS.border}40`
                  }}
                >
                  <TableCell sx={{ color: SF_COLORS.cyan, fontFamily: 'monospace', fontSize: '0.8rem' }}>
                    {trace.span_id.substring(0, 8)}...
                  </TableCell>
                  <TableCell sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>
                    {trace.name}
                  </TableCell>
                  <TableCell sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>
                    {trace.duration_ms.toFixed(2)}ms
                  </TableCell>
                  <TableCell sx={{ color: trace.status === 'error' ? SF_COLORS.error : SF_COLORS.success, fontFamily: '"Share Tech Mono"' }}>
                    {trace.status.toUpperCase()}
                  </TableCell>
                </TableRow>
              ))}
              {traces.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4} align="center" sx={{ color: SF_COLORS.text, py: 4, fontFamily: '"Share Tech Mono"' }}>
                    NO TRACE DATA AVAILABLE
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </GlassPanel>
    </Box>
  );
};

export default Traces;
