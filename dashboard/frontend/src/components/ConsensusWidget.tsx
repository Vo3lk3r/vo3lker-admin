import React from 'react';
import { Box, Typography, Chip, LinearProgress } from '@mui/material';
import { SF_COLORS } from './SciFiComponents';

interface Proposal {
    id: string;
    title: string;
    status: string;
    creator: string;
    approvals: number;
    rejections: number;
}

interface ConsensusWidgetProps {
    data: {
        proposals: Proposal[];
    } | null;
}

export const ConsensusWidget: React.FC<ConsensusWidgetProps> = ({ data }) => {
    if (!data || !data.proposals || data.proposals.length === 0) {
        return (
            <Box sx={{ p: 2, border: `1px solid ${SF_COLORS.cyan}20`, bgcolor: `${SF_COLORS.cyan}05`, height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"', opacity: 0.5 }}>
                    NO ACTIVE PROPOSALS
                </Typography>
            </Box>
        );
    }

    return (
        <Box sx={{ p: 2, border: `1px solid ${SF_COLORS.cyan}40`, bgcolor: `${SF_COLORS.cyan}05`, height: '100%' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, borderBottom: `1px solid ${SF_COLORS.cyan}20` }}>
                <Typography variant="overline" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                    FEDERATED CONSENSUS
                </Typography>
            </Box>

            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
                {data.proposals.map(proposal => {
                    const totalVotes = proposal.approvals + proposal.rejections;
                    const approvalPct = totalVotes > 0 ? (proposal.approvals / totalVotes) * 100 : 0;

                    return (
                        <Box key={proposal.id} sx={{ p: 1, border: `1px solid ${SF_COLORS.cyan}20`, position: 'relative' }}>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 0.5 }}>
                                <Typography variant="caption" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold', fontSize: '0.75rem' }}>
                                    {proposal.title.toUpperCase()}
                                </Typography>
                                <Chip
                                    label={proposal.status.toUpperCase()}
                                    size="small"
                                    sx={{
                                        height: 16,
                                        fontSize: '0.6rem',
                                        bgcolor: proposal.status === 'active' ? `${SF_COLORS.warning}20` : `${SF_COLORS.success}20`,
                                        color: proposal.status === 'active' ? SF_COLORS.warning : SF_COLORS.success,
                                        border: `1px solid ${proposal.status === 'active' ? SF_COLORS.warning : SF_COLORS.success}40`,
                                        fontFamily: '"Share Tech Mono"'
                                    }}
                                />
                            </Box>

                            <Typography variant="caption" color={SF_COLORS.text} sx={{ display: 'block', fontSize: '0.65rem', mb: 1, opacity: 0.7 }}>
                                CREATOR: {proposal.creator.toUpperCase()}
                            </Typography>

                            <Box sx={{ mt: 1 }}>
                                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                                    <Typography variant="caption" color={SF_COLORS.success} sx={{ fontSize: '0.6rem' }}>
                                        YES: {proposal.approvals}
                                    </Typography>
                                    <Typography variant="caption" color={SF_COLORS.error} sx={{ fontSize: '0.6rem' }}>
                                        NO: {proposal.rejections}
                                    </Typography>
                                </Box>
                                <LinearProgress
                                    variant="determinate"
                                    value={approvalPct}
                                    sx={{
                                        height: 4,
                                        bgcolor: `${SF_COLORS.error}20`,
                                        '& .MuiLinearProgress-bar': { bgcolor: SF_COLORS.success }
                                    }}
                                />
                            </Box>
                        </Box>
                    );
                })}
            </Box>
        </Box>
    );
};
