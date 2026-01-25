import React, { useEffect, useState } from 'react';
import { Box, Typography, Table, TableBody, TableCell, TableHead, TableRow } from '@mui/material';
import DescriptionIcon from '@mui/icons-material/Description';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import DownloadIcon from '@mui/icons-material/Download';
import { GlassPanel, TechButton, SF_COLORS } from '../components/SciFiComponents';
import { getEvalDetails } from '../api';
import { EvalDetail } from '../types';

const Review: React.FC = () => {
    const [evalDetails, setEvalDetails] = useState<EvalDetail[]>([]);

    useEffect(() => {
        const fetchDetails = async () => {
            try {
                const data = await getEvalDetails();
                setEvalDetails(data);
            } catch (error) {
                console.error("Failed to fetch eval details", error);
            }
        };
        fetchDetails();
        const interval = setInterval(fetchDetails, 10000);
        return () => clearInterval(interval);
    }, []);

    const getStatusColor = (status: string) => {
        switch (status?.toLowerCase()) {
            case 'pass': return SF_COLORS.success;
            case 'partial': return SF_COLORS.warning;
            case 'fail': return SF_COLORS.error;
            default: return SF_COLORS.text;
        }
    };

    return (
        <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Typography variant="h4" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, mb: 1 }}>
                MISSION DEBRIEF // ARTIFACTS
            </Typography>

            {/* ROW 1: Report Gallery */}
            <GlassPanel sx={{ height: '20%', display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.blue, mb: 2 }}>
                    GENERATED REPORTS
                </Typography>
                <Box component="div" sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' } }}>
                    {['report_2026-01-22_0800.pdf', 'audit_trail_v2.json', 'compliance_snapshot.zip'].map((file) => (
                        <Box component="div" key={file}>
                            <Box sx={{
                                p: 2,
                                border: `1px solid ${SF_COLORS.blue}40`,
                                bgcolor: `${SF_COLORS.blue}10`,
                                display: 'flex',
                                flexDirection: 'column',
                                gap: 1,
                                transition: 'all 0.3s ease',
                                '&:hover': {
                                    border: `1px solid ${SF_COLORS.blue}`,
                                    bgcolor: `${SF_COLORS.blue}20`,
                                    transform: 'translateY(-2px)'
                                }
                            }}>
                                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                    <DescriptionIcon sx={{ color: SF_COLORS.blue }} />
                                    <Typography variant="body1" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>{file}</Typography>
                                </Box>
                                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, opacity: 0.7 }}>2.4 MB • Generated 2h ago</Typography>
                                <Box sx={{ mt: 1 }}>
                                    <TechButton size="small" startIcon={<DownloadIcon />} color={SF_COLORS.blue}>Download</TechButton>
                                </Box>
                            </Box>
                        </Box>
                    ))}
                </Box>
            </GlassPanel>

            {/* ROW 2: Evaluation Details Table */}
            <GlassPanel sx={{ flexGrow: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, mb: 2 }}>
                    EVALUATION RESULTS ({evalDetails.length} Queries)
                </Typography>
                <Box sx={{ flexGrow: 1, overflow: 'auto' }}>
                    <Table stickyHeader size="small" sx={{ '& .MuiTableCell-root': { fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.border}`, color: SF_COLORS.text } }}>
                        <TableHead>
                            <TableRow>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Query ID</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Timestamp</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Step Accuracy</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Data Integrity</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Completion</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Semantic</TableCell>
                                <TableCell sx={{ bgcolor: SF_COLORS.bgDeep, color: SF_COLORS.cyan }}>Perf Gov</TableCell>
                            </TableRow>
                        </TableHead>
                        <TableBody>
                            {evalDetails.map((row) => (
                                <TableRow key={row.query_id} hover sx={{ '&:hover': { bgcolor: 'rgba(255,255,255,0.05)' } }}>
                                    <TableCell>{row.query_id}</TableCell>
                                    <TableCell>{new Date(row.timestamp).toLocaleTimeString()}</TableCell>
                                    {['step_accuracy', 'data_integrity', 'completion_rate', 'semantic_quality', 'performance_governance'].map(metric => {
                                        const result = row.evaluators[metric];
                                        const status = result?.status || '-';
                                        const score = result?.score !== undefined ? `(${result.score.toFixed(2)})` : '';
                                        return (
                                            <TableCell key={metric} sx={{ color: getStatusColor(status) }}>
                                                {status.toUpperCase()} {score}
                                            </TableCell>
                                        );
                                    })}
                                </TableRow>
                            ))}
                        </TableBody>
                    </Table>
                </Box>
            </GlassPanel>

            {/* ROW 3: Approval Gates */}
            <GlassPanel sx={{ height: 'auto' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, mb: 2 }}>
                    DEPLOYMENT GATES
                </Typography>
                <Box component="div" sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <Box component="div">
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <CheckCircleOutlineIcon sx={{ color: SF_COLORS.success }} />
                            <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.success }}>ALL CHECKS PASSED</Typography>
                        </Box>
                        <Typography variant="body2" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, ml: 4 }}>System ready for immediate deployment.</Typography>
                    </Box>
                    <Box component="div">
                        <Box sx={{ display: 'flex', gap: 2 }}>
                            <TechButton color={SF_COLORS.success} sx={{ minWidth: 150 }}>
                                APPROVE RELEASE
                            </TechButton>
                            <TechButton color={SF_COLORS.error} sx={{ minWidth: 150 }}>
                                REJECT
                            </TechButton>
                        </Box>
                    </Box>
                </Box>
            </GlassPanel>
        </Box>
    );
};

export default Review;
