
import React from 'react';
import { Box, Typography, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Chip } from '@mui/material';
import GavelIcon from '@mui/icons-material/Gavel';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';

interface Agreement {
    id: string;
    provider_swarm: string;
    consumer_swarm: string;
    service_type: string;
    price: number;
    status: string;
    compliance_score: number;
}

interface SLAWidgetProps {
    agreements: Agreement[];
}

const SLAWidget: React.FC<SLAWidgetProps> = ({ agreements }) => {
    const getStatusIcon = (status: string) => {
        switch (status) {
            case 'active': return <CheckCircleIcon sx={{ fontSize: 14, color: '#00ff88' }} />;
            case 'breached': return <ErrorIcon sx={{ fontSize: 14, color: '#ff4444' }} />;
            case 'disputed': return <GavelIcon sx={{ fontSize: 14, color: '#ffcc00' }} />;
            default: return null;
        }
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'active': return '#00ff88';
            case 'breached': return '#ff4444';
            case 'disputed': return '#ffcc00';
            default: return '#00f2ff';
        }
    };

    return (
        <Paper sx={{
            p: 1.5,
            bgcolor: 'rgba(10, 25, 41, 0.7)',
            border: '1px solid rgba(0, 242, 255, 0.2)',
            height: '100%',
            display: 'flex',
            flexDirection: 'column'
        }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
                <Typography sx={{ color: '#00f2ff', fontSize: '0.8rem', fontWeight: 'bold', fontFamily: "'Share Tech Mono', monospace" }}>
                    SERVICE LEVEL AGREEMENTS (SSA)
                </Typography>
                <Chip
                    label={`${agreements.length} TOTAL`}
                    size="small"
                    sx={{ height: 16, fontSize: '0.6rem', bgcolor: 'rgba(0, 242, 255, 0.1)', color: '#00f2ff', border: '1px solid rgba(0, 242, 255, 0.3)' }}
                />
            </Box>

            <TableContainer sx={{ flexGrow: 1, overflow: 'auto' }}>
                <Table size="small" stickyHeader>
                    <TableHead>
                        <TableRow>
                            <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>AGREEMENT</TableCell>
                            <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>PARTIES</TableCell>
                            <TableCell sx={{ bgcolor: 'rgba(10, 25, 41, 0.9)', color: '#00f2ff', borderBottom: '1px solid rgba(0, 242, 255, 0.2)', py: 0.5, fontSize: '0.7rem' }}>STATUS</TableCell>
                        </TableRow>
                    </TableHead>
                    <TableBody>
                        {agreements.map((ssa) => (
                            <TableRow key={ssa.id} sx={{ '&:hover': { bgcolor: 'rgba(0, 242, 255, 0.05)' } }}>
                                <TableCell sx={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)', py: 0.5 }}>
                                    <Typography sx={{ color: '#fff', fontSize: '0.7rem' }}>{ssa.id}</Typography>
                                    <Typography sx={{ color: 'rgba(255,255,255,0.5)', fontSize: '0.6rem' }}>{ssa.service_type.toUpperCase()}</Typography>
                                </TableCell>
                                <TableCell sx={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)', py: 0.5 }}>
                                    <Typography sx={{ color: '#00f2ff', fontSize: '0.6rem' }}>P: {ssa.provider_swarm}</Typography>
                                    <Typography sx={{ color: '#fff', fontSize: '0.6rem' }}>C: {ssa.consumer_swarm}</Typography>
                                </TableCell>
                                <TableCell sx={{ borderBottom: '1px solid rgba(255, 255, 255, 0.05)', py: 0.5 }}>
                                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                                        {getStatusIcon(ssa.status)}
                                        <Typography sx={{ color: getStatusColor(ssa.status), fontSize: '0.6rem', fontWeight: 'bold' }}>
                                            {ssa.status.toUpperCase()}
                                        </Typography>
                                    </Box>
                                    <Typography sx={{ color: ssa.compliance_score >= 0.9 ? '#00ff88' : '#ff4444', fontSize: '0.5rem' }}>
                                        Score: {(ssa.compliance_score * 100).toFixed(0)}%
                                    </Typography>
                                </TableCell>
                            </TableRow>
                        ))}
                    </TableBody>
                </Table>
            </TableContainer>
        </Paper>
    );
};

export default SLAWidget;
