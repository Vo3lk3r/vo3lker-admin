
import React from 'react';
import {
  Box,
  Typography,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Tooltip
} from '@mui/material';
import GavelIcon from '@mui/icons-material/Gavel';

interface Auction {
  id: string;
  capability: string;
  swarm_id: string;
  repo: string;
  min_bid: number;
  expires_at: string;
  status: string;
}

interface AuctionWidgetProps {
  auctions: Auction[];
}

const AuctionWidget: React.FC<AuctionWidgetProps> = ({ auctions }) => {
  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1, gap: 1 }}>
        <GavelIcon sx={{ color: '#00f2ff', fontSize: '1.2rem' }} />
        <Typography variant="subtitle2" sx={{ color: '#00f2ff', fontWeight: 'bold', letterSpacing: '0.1em' }}>
          CAPABILITY AUCTIONS (PHASE 93)
        </Typography>
      </Box>

      <TableContainer sx={{ flexGrow: 1, overflow: 'auto' }}>
        <Table size="small" stickyHeader>
          <TableHead>
            <TableRow>
              <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>CAPABILITY</TableCell>
              <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>MIN BID</TableCell>
              <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>EXPIRES</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {auctions.length === 0 ? (
              <TableRow>
                <TableCell colSpan={3} sx={{ color: 'rgba(255,255,255,0.3)', textAlign: 'center', py: 2, border: 'none' }}>
                  No active auctions
                </TableCell>
              </TableRow>
            ) : (
              auctions.map((auction) => (
                <TableRow key={auction.id} sx={{ '&:hover': { bgcolor: 'rgba(0, 242, 255, 0.05)' } }}>
                  <TableCell sx={{ color: '#fff', borderBottom: '1px solid rgba(0, 242, 255, 0.1)', py: 0.5 }}>
                    <Tooltip title={`Seller: ${auction.swarm_id} (${auction.repo})`}>
                      <Typography variant="body2" sx={{ fontSize: '0.75rem', fontWeight: 'medium' }}>
                        {auction.capability}
                      </Typography>
                    </Tooltip>
                  </TableCell>
                  <TableCell sx={{ color: '#00ff00', borderBottom: '1px solid rgba(0, 242, 255, 0.1)', py: 0.5, fontSize: '0.75rem' }}>
                    ${auction.min_bid.toFixed(2)}
                  </TableCell>
                  <TableCell sx={{ color: '#aaa', borderBottom: '1px solid rgba(0, 242, 255, 0.1)', py: 0.5 }}>
                    <Chip
                      label={new Date(auction.expires_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      size="small"
                      sx={{
                        height: '18px',
                        fontSize: '0.65rem',
                        bgcolor: 'rgba(255, 255, 255, 0.05)',
                        color: '#aaa',
                        border: '1px solid rgba(255, 255, 255, 0.1)'
                      }}
                    />
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </Box>
  );
};

export default AuctionWidget;
