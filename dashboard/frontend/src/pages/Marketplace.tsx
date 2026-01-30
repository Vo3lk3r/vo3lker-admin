import React, { useEffect, useState } from 'react';
import { Box, Typography, Grid } from '@mui/material';
import {
    getCapabilities,
    getActiveAuctions,
    getMarketEquilibrium,
    getSLAAgreements,
    getEconomicStatus,
    getMarketStatus
} from '../api';
import { GlassPanel, SF_COLORS, SciFiHeader } from '../components/SciFiComponents';
import DiscoveryWidget from '../components/DiscoveryWidget';
import AuctionWidget from '../components/AuctionWidget';
import EquilibriumWidget from '../components/EquilibriumWidget';
import SLAWidget from '../components/SLAWidget';
import { EconomicWidget } from '../components/EconomicWidget';
import { MarketWidget } from '../components/MarketWidget';

const Marketplace: React.FC = () => {
    const [capabilities, setCapabilities] = useState<any[]>([]);
    const [auctions, setAuctions] = useState<any[]>([]);
    const [equilibrium, setEquilibrium] = useState<any>(null);
    const [agreements, setAgreements] = useState<any[]>([]);
    const [economicStatus, setEconomicStatus] = useState<any>(null);
    const [marketStatus, setMarketStatus] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    const fetchData = async () => {
        try {
            const results = await Promise.allSettled([
                getCapabilities(),
                getActiveAuctions(),
                getMarketEquilibrium(),
                getSLAAgreements(),
                getEconomicStatus(),
                getMarketStatus()
            ]);

            const [caps, aucs, eq, sla, eco, mkt] = results;

            if (caps.status === 'fulfilled') setCapabilities(caps.value.data.capabilities || []);
            if (aucs.status === 'fulfilled') setAuctions(aucs.value.data.auctions || []);
            if (eq.status === 'fulfilled') setEquilibrium(eq.value.data);
            if (sla.status === 'fulfilled') setAgreements(sla.value.data.agreements || []);
            if (eco.status === 'fulfilled') setEconomicStatus(eco.value.data);
            if (mkt.status === 'fulfilled') setMarketStatus(mkt.value.data);

        } catch (error) {
            console.error("Marketplace data fetch failed", error);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchData();
        const interval = setInterval(fetchData, 10000); // 10s refresh
        return () => clearInterval(interval);
    }, []);

    return (
        <Box sx={{ flexGrow: 1 }}>
            <SciFiHeader title="CAPABILITY MARKETPLACE" subtitle="Federated Resource Trading (Phase 93)" />

            <Grid container spacing={3} sx={{ mt: 1 }}>
                {/* Economic & Market Overview */}
                <Grid item xs={12} md={4}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                        <GlassPanel>
                            <EconomicWidget data={economicStatus} />
                        </GlassPanel>
                        <GlassPanel>
                            <MarketWidget data={marketStatus} />
                        </GlassPanel>
                        <GlassPanel>
                            <EquilibriumWidget data={equilibrium} />
                        </GlassPanel>
                    </Box>
                </Grid>

                {/* Main Trading Floor */}
                <Grid item xs={12} md={8}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
                        <GlassPanel sx={{ minHeight: 400 }}>
                            <DiscoveryWidget capabilities={capabilities} />
                        </GlassPanel>

                        <Grid container spacing={3}>
                            <Grid item xs={12} lg={7}>
                                <GlassPanel sx={{ height: 350 }}>
                                    <AuctionWidget auctions={auctions} />
                                </GlassPanel>
                            </Grid>
                            <Grid item xs={12} lg={5}>
                                <GlassPanel sx={{ height: 350 }}>
                                    <SLAWidget agreements={agreements} />
                                </GlassPanel>
                            </Grid>
                        </Grid>
                    </Box>
                </Grid>
            </Grid>

            {/* Marketplace Status Ticker */}
            <Box sx={{
                mt: 4,
                p: 1,
                bgcolor: `${SF_COLORS.bgLight}`,
                borderTop: `1px solid ${SF_COLORS.border}`,
                display: 'flex',
                gap: 4
            }}>
                <Typography variant="caption" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' }}>
                    MARKET_STATUS: ACTIVE
                </Typography>
                <Typography variant="caption" sx={{ color: SF_COLORS.gold, fontFamily: '"Share Tech Mono"' }}>
                    TOTAL_CAPABILITIES: {capabilities.length}
                </Typography>
                <Typography variant="caption" sx={{ color: SF_COLORS.success, fontFamily: '"Share Tech Mono"' }}>
                    ACTIVE_AUCTIONS: {auctions.length}
                </Typography>
                <Typography variant="caption" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', ml: 'auto' }}>
                    LAST_UPDATE: {new Date().toLocaleTimeString()}
                </Typography>
            </Box>
        </Box>
    );
};

export default Marketplace;
