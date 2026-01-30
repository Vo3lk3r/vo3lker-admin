
import React from 'react';
import {
  Typography,
  Box,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Tooltip
} from '@mui/material';
import { SciFiCard, SciFiHeader } from './SciFiComponents';
import { Capability } from '../types';

interface DiscoveryWidgetProps {
  capabilities: Capability[];
}

const DiscoveryWidget: React.FC<DiscoveryWidgetProps> = ({ capabilities }) => {
  return (
    <SciFiCard sx={{ height: '100%' }}>
      <SciFiHeader title="SWARM SERVICE DISCOVERY" subtitle="Mesh Network" />

      <Box sx={{ p: 2, height: '300px', overflowY: 'auto' }}>
        {capabilities.length === 0 ? (
          <Typography sx={{ color: 'rgba(0, 242, 255, 0.5)', textAlign: 'center', mt: 4 }}>
            NO CAPABILITIES DISCOVERED IN MESH
          </Typography>
        ) : (
          <TableContainer>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)' }}>CAPABILITY</TableCell>
                  <TableCell sx={{ color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)' }}>PROVIDER</TableCell>
                  <TableCell sx={{ color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)' }}>REPO</TableCell>
                  <TableCell sx={{ color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)' }}>STATUS</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {capabilities.map((cap, index) => (
                  <TableRow key={`${cap.repo}-${cap.swarm_id}-${cap.name}-${index}`}>
                    <TableCell sx={{ color: '#fff', borderBottom: '1px solid rgba(0, 242, 255, 0.1)' }}>
                      <Tooltip title={cap.description}>
                        <Typography variant="body2" sx={{ fontWeight: 'bold' }}>{cap.name}</Typography>
                      </Tooltip>
                    </TableCell>
                    <TableCell sx={{ color: '#aaa', borderBottom: '1px solid rgba(0, 242, 255, 0.1)' }}>
                      {cap.swarm_id}
                    </TableCell>
                    <TableCell sx={{ color: '#aaa', borderBottom: '1px solid rgba(0, 242, 255, 0.1)' }}>
                      <Chip
                        label={cap.repo}
                        size="small"
                        variant="outlined"
                        sx={{ color: '#00f2ff', borderColor: 'rgba(0, 242, 255, 0.3)', fontSize: '0.7rem' }}
                      />
                    </TableCell>
                    <TableCell sx={{ borderBottom: '1px solid rgba(0, 242, 255, 0.1)' }}>
                      <Chip
                        label="ACTIVE"
                        size="small"
                        sx={{ bgcolor: 'rgba(0, 255, 0, 0.1)', color: '#00ff00', fontSize: '0.6rem', height: '16px' }}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Box>
    </SciFiCard>
  );
};

export default DiscoveryWidget;
