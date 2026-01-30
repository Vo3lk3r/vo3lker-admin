import React from 'react';
import { Box, Typography, Tooltip } from '@mui/material';
import { SF_COLORS } from './SciFiComponents';

interface SovereigntyWidgetProps {
    data: {
        chain_height: number;
        latest_hash: string;
        recent_blocks: Array<{
            index: number;
            timestamp: string;
            hash: string;
            tx_count: number;
            type: string;
        }>;
        policies_count: number;
        state_roots: Record<string, string>;
    } | null;
}

export const SovereigntyWidget: React.FC<SovereigntyWidgetProps> = ({ data }) => {
    if (!data) return null;

    return (
        <Box sx={{ p: 2, border: `1px solid ${SF_COLORS.cyan}40`, bgcolor: `${SF_COLORS.cyan}05` }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, borderBottom: `1px solid ${SF_COLORS.cyan}20` }}>
                <Typography variant="overline" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                    SOVEREIGN L2 MESH
                </Typography>
                <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"' }}>
                    HEIGHT: {data.chain_height}
                </Typography>
            </Box>

            {/* Latest Hash */}
            <Box sx={{ mb: 2, p: 1, bgcolor: `${SF_COLORS.bgLight}80`, border: `1px dashed ${SF_COLORS.cyan}30` }}>
                <Typography variant="caption" color={SF_COLORS.cyan} sx={{ display: 'block', fontSize: '0.6rem', opacity: 0.7 }}>
                    LATEST_STATE_ROOT
                </Typography>
                <Typography variant="body2" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.75rem', wordBreak: 'break-all' }}>
                    {data.latest_hash}
                </Typography>
            </Box>

            {/* Block Visualization */}
            <Box sx={{ display: 'flex', gap: 0.5, mb: 2, overflowX: 'auto', pb: 1 }}>
                {data.recent_blocks.map((block) => (
                    <Tooltip
                        key={block.index}
                        title={`Block #${block.index} | Type: ${block.type} | TXs: ${block.tx_count}`}
                        arrow
                    >
                        <Box
                            sx={{
                                width: 20,
                                height: 20,
                                bgcolor: block.type === 'GENESIS' ? SF_COLORS.gold :
                                         block.type === 'POLICY_UPDATE' ? SF_COLORS.blue :
                                         SF_COLORS.cyan,
                                opacity: 0.8,
                                border: `1px solid ${SF_COLORS.bg}`,
                                cursor: 'help',
                                '&:hover': { opacity: 1, transform: 'scale(1.1)' },
                                transition: 'all 0.2s'
                            }}
                        />
                    </Tooltip>
                ))}
            </Box>

            {/* Policy & State Root Summary */}
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1 }}>
                <Box>
                    <Typography variant="caption" color={SF_COLORS.text} sx={{ display: 'block', fontSize: '0.65rem' }}>
                        SOVEREIGN_POLICIES
                    </Typography>
                    <Typography variant="body2" color={SF_COLORS.gold} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                        {data.policies_count} ACTIVE
                    </Typography>
                </Box>
                <Box sx={{ textAlign: 'right' }}>
                    <Typography variant="caption" color={SF_COLORS.text} sx={{ display: 'block', fontSize: '0.65rem' }}>
                        STATE_ANCHORS
                    </Typography>
                    <Typography variant="body2" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                        {Object.keys(data.state_roots).length} VERIFIED
                    </Typography>
                </Box>
            </Box>
        </Box>
    );
};
