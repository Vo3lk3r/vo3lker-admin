import React from 'react';
import { Box, Typography } from '@mui/material';
import { SF_COLORS } from './SciFiComponents';

interface MarketWidgetProps {
    data: {
        open_orders: Array<{
            id: string;
            swarm_id: string;
            repo: string;
            type: string;
            resource: string;
            amount: number;
            price: number;
        }>;
        recent_trades: Array<{
            content: string;
            timestamp: string;
            repo: string;
        }>;
    } | null;
}

export const MarketWidget: React.FC<MarketWidgetProps> = ({ data }) => {
    if (!data) return null;

    return (
        <Box sx={{ p: 2, border: `1px solid ${SF_COLORS.cyan}40`, bgcolor: `${SF_COLORS.cyan}05`, height: '100%', display: 'flex', flexDirection: 'column' }}>
            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1, borderBottom: `1px solid ${SF_COLORS.cyan}20` }}>
                <Typography variant="overline" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', fontWeight: 'bold' }}>
                    RESOURCE MARKETPLACE
                </Typography>
            </Box>

            {/* Open Orders */}
            <Box sx={{ flexGrow: 1, mb: 2, overflow: 'hidden' }}>
                <Typography variant="caption" color={SF_COLORS.cyan} sx={{ fontFamily: '"Share Tech Mono"', display: 'block', mb: 1, opacity: 0.8 }}>
                    OPEN ORDERS ({data.open_orders.length})
                </Typography>
                <Box sx={{ maxHeight: 150, overflowY: 'auto', pr: 1 }}>
                    {data.open_orders.length === 0 ? (
                        <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"', opacity: 0.5 }}>
                            NO OPEN ORDERS
                        </Typography>
                    ) : (
                        data.open_orders.map(order => (
                            <Box key={order.id} sx={{ mb: 0.5, p: 0.5, bgcolor: order.type === 'buy' ? `${SF_COLORS.success}10` : `${SF_COLORS.error}10`, display: 'flex', justifyContent: 'space-between', border: `1px solid ${order.type === 'buy' ? SF_COLORS.success : SF_COLORS.error}20` }}>
                                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.65rem', color: order.type === 'buy' ? SF_COLORS.success : SF_COLORS.error }}>
                                    {order.type.toUpperCase()} {order.amount} {order.resource}
                                </Typography>
                                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.65rem', color: SF_COLORS.text }}>
                                    @ ${order.price}
                                </Typography>
                            </Box>
                        ))
                    )}
                </Box>
            </Box>

            {/* Recent Trades */}
            <Box sx={{ flexGrow: 1, overflow: 'hidden' }}>
                <Typography variant="caption" color={SF_COLORS.gold} sx={{ fontFamily: '"Share Tech Mono"', display: 'block', mb: 1, opacity: 0.8 }}>
                    RECENT SETTLEMENTS
                </Typography>
                <Box sx={{ maxHeight: 150, overflowY: 'auto', pr: 1 }}>
                    {data.recent_trades.length === 0 ? (
                        <Typography variant="caption" color={SF_COLORS.text} sx={{ fontFamily: '"Share Tech Mono"', opacity: 0.5 }}>
                            NO RECENT TRADES
                        </Typography>
                    ) : (
                        data.recent_trades.map((trade, idx) => (
                            <Box key={idx} sx={{ mb: 0.5, p: 0.5, borderLeft: `2px solid ${SF_COLORS.gold}40`, bgcolor: `${SF_COLORS.gold}05` }}>
                                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.6rem', display: 'block', color: SF_COLORS.text }}>
                                    {trade.content.replace('TRADE EXECUTED: ', '')}
                                </Typography>
                                <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', fontSize: '0.55rem', opacity: 0.6, color: SF_COLORS.text }}>
                                    {trade.repo.toUpperCase()} | {new Date(trade.timestamp).toLocaleTimeString()}
                                </Typography>
                            </Box>
                        ))
                    )}
                </Box>
            </Box>
        </Box>
    );
};
