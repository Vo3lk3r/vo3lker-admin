import React, { useEffect, useState } from 'react';
import { Box, Typography, LinearProgress } from '@mui/material';
import Grid from '@mui/material/Grid';
import { getSystemStatus, getAgents, getEvalMetrics, getComplianceAlerts, getCostMetrics, getTrainingStatus, getEconomicStatus, getMarketStatus, getConsensusProposals, getCapabilities, getActiveAuctions, getMarketEquilibrium, getSLAAgreements, getSovereigntyStatus } from '../api';
import { SystemStatus, Agent, EvalMetrics, ComplianceAlert, CostMetrics, TrainingStatus, Capability } from '../types';
import { GlassPanel, SF_COLORS, StatusIndicator, MetricCard, NetworkGraph, LogTerminal } from '../components/SciFiComponents';
import { CostWidget } from '../components/CostWidget';
import { EconomicWidget } from '../components/EconomicWidget';
import { MarketWidget } from '../components/MarketWidget';
import { SovereigntyWidget } from '../components/SovereigntyWidget';
import { ConsensusWidget } from '../components/ConsensusWidget';
import DiscoveryWidget from '../components/DiscoveryWidget';
import TopologyGraph from '../components/TopologyGraph';
import AuctionWidget from '../components/AuctionWidget';
import EquilibriumWidget from '../components/EquilibriumWidget';
import SLAWidget from '../components/SLAWidget';
import NeuralSynthesisWidget from '../components/NeuralSynthesisWidget';

const Wallboard: React.FC = () => {
    const [status, setStatus] = useState<SystemStatus | null>(null);
    const [agents, setAgents] = useState<Agent[]>([]);
    const [metrics, setMetrics] = useState<EvalMetrics | null>(null);
    const [costMetrics, setCostMetrics] = useState<CostMetrics | null>(null);
    const [trainingStatus, setTrainingStatus] = useState<TrainingStatus | null>(null);
    const [economicStatus, setEconomicStatus] = useState<any>(null);
    const [marketStatus, setMarketStatus] = useState<any>(null);
    const [sovereigntyStatus, setSovereigntyStatus] = useState<any>(null);
    const [consensusStatus, setConsensusStatus] = useState<any>(null);
    const [capabilities, setCapabilities] = useState<Capability[]>([]);
    const [auctions, setAuctions] = useState<any[]>([]);
    const [equilibrium, setEquilibrium] = useState<any>(null);
    const [agreements, setAgreements] = useState<any[]>([]);
    const [alerts, setAlerts] = useState<ComplianceAlert[]>([]);
    const [netHistory, setNetHistory] = useState<number[]>(new Array(30).fill(0));
    const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

    const fetchData = async () => {
        try {
            const results = await Promise.allSettled([
                getSystemStatus(),
                getAgents(),
                getEvalMetrics(),
                getComplianceAlerts(),
                getCostMetrics(),
                getTrainingStatus(),
                getEconomicStatus(),
                getMarketStatus(),
                getConsensusProposals(),
                getCapabilities(),
                getActiveAuctions(),
                getMarketEquilibrium(),
                getSLAAgreements(),
                getSovereigntyStatus()
            ]);

            const [s, a, m, c, cm, ts, eco, mkt, con, caps, aucs, eq, sla, sov] = results;

            if (s.status === 'fulfilled') setStatus(s.value.data);
            else console.error("Failed to fetch system status", s.reason);

            if (a.status === 'fulfilled') setAgents(a.value.data);
            else console.error("Failed to fetch agents", a.reason);

            if (m.status === 'fulfilled') setMetrics(m.value);
            else console.error("Failed to fetch eval metrics", m.reason);

            if (c.status === 'fulfilled') setAlerts(c.value.data);
            else console.error("Failed to fetch compliance alerts", c.reason);

            if (cm.status === 'fulfilled') setCostMetrics(cm.value);
            else console.error("Failed to fetch cost metrics", cm.reason);

            if (ts.status === 'fulfilled') setTrainingStatus(ts.value.data);
            else console.error("Failed to fetch training status", ts.reason);

            if (eco.status === 'fulfilled') setEconomicStatus(eco.value.data);
            else console.error("Failed to fetch economic status", eco.reason);

            if (mkt.status === 'fulfilled') setMarketStatus(mkt.value.data);
            else console.error("Failed to fetch market status", mkt.reason);

            if (con.status === 'fulfilled') setConsensusStatus(con.value.data);
            else console.error("Failed to fetch consensus proposals", con.reason);

            if (caps.status === 'fulfilled') setCapabilities(caps.value.data.capabilities || []);
            else console.error("Failed to fetch capabilities", caps.reason);

            if (aucs.status === 'fulfilled') setAuctions(aucs.value.data.auctions || []);
            else console.error("Failed to fetch active auctions", aucs.reason);

            if (eq.status === 'fulfilled') setEquilibrium(eq.value.data);
            else console.error("Failed to fetch market equilibrium", eq.reason);

            if (sla.status === 'fulfilled') setAgreements(sla.value.data.agreements || []);
            else console.error("Failed to fetch SLA agreements", sla.reason);

            if (sov.status === 'fulfilled') setSovereigntyStatus(sov.value.data);
            else console.error("Failed to fetch sovereignty status", sov.reason);

            if (s.status === 'fulfilled') {
                setNetHistory(prev => [...prev.slice(1), s.value.data.net_mbps]);
            }
            setLastUpdate(new Date());
        } catch (error) {
            console.error("Critical failure in dashboard data fetch", error);
        }
    };

    useEffect(() => {
        fetchData(); // Initial fetch
        const interval = setInterval(fetchData, 5000); // Auto-refresh every 5s
        return () => clearInterval(interval);
    }, []);

    return (
        <Box sx={{ flexGrow: 1, height: '100%', display: 'flex', flexDirection: 'column' }}>
            {/* ROW 1: KPI Ticker */}
            <Grid container spacing={2} sx={{ mb: 3 }}>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="NET TRAFFIC"
                        value={status?.net_mbps ?? 0}
                        unit="MBPS"
                        color={SF_COLORS.cyan}
                    />
                </Grid>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="EVAL PASS"
                        value={`${metrics?.pass_rate ?? '--'}%`}
                        color={metrics?.pass_rate && metrics.pass_rate < 70 ? SF_COLORS.error : SF_COLORS.blue}
                    />
                </Grid>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="P95 LATENCY"
                        value={metrics?.p95_latency_ms ?? '--'}
                        unit="ms"
                        color={metrics?.p95_latency_ms && metrics.p95_latency_ms > 47.85 ? SF_COLORS.warning : SF_COLORS.gold}
                    />
                </Grid>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="SWARM ALIGN"
                        value={trainingStatus?.swarm_metrics?.alignment_score ?? '--'}
                        color={trainingStatus?.swarm_metrics?.alignment_score && trainingStatus.swarm_metrics.alignment_score < 0.8 ? SF_COLORS.warning : SF_COLORS.success}
                    />
                </Grid>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="MEM DENSITY"
                        value={`${trainingStatus?.swarm_metrics?.memory_density ?? '--'}%`}
                        color={SF_COLORS.cyan}
                    />
                </Grid>
                <Grid item xs={1.7}>
                    <MetricCard
                        label="EVO SPEED"
                        value={`${trainingStatus?.swarm_metrics?.evolution_speed ?? '--'}x`}
                        color={SF_COLORS.gold}
                    />
                </Grid>
                <Grid item xs={1.8}>
                    <MetricCard
                        label="ACTIVE ALERTS"
                        value={alerts.length}
                        color={alerts.length > 0 ? SF_COLORS.error : SF_COLORS.success}
                    />
                </Grid>
            </Grid>

            {/* ROW 2: Matrices */}
            <Grid container spacing={3} sx={{ mb: 2, flexGrow: 1 }}>
                {/* Agent Health & Network */}
                <Grid item xs={3}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 2 }}>
                        <GlassPanel sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
                            <Typography variant="h6" color={SF_COLORS.gold} sx={{ mb: 2, fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.gold}40` }}>
                                AGENT GRID
                            </Typography>
                            <Grid container spacing={1}>
                                {agents.map(agent => (
                                    <Grid item xs={12} key={agent.name}>
                                        <Box sx={{
                                            display: 'flex',
                                            justifyContent: 'space-between',
                                            alignItems: 'center',
                                            p: 1,
                                            border: `1px solid ${SF_COLORS.blue}40`,
                                            bgcolor: agent.status === 'active' ? `${SF_COLORS.blue}10` : 'transparent'
                                        }}>
                                            <Typography variant="body2" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>{agent.name.toUpperCase()}</Typography>
                                            <StatusIndicator status={agent.status === 'active' ? 'online' : 'offline'} />
                                        </Box>
                                    </Grid>
                                ))}
                            </Grid>
                        </GlassPanel>

                        <GlassPanel sx={{ height: 180 }}>
                            <Typography variant="overline" color={SF_COLORS.cyan} sx={{ mb: 1, display: 'block', fontFamily: '"Share Tech Mono"' }}>
                                NETWORK TRAFFIC
                            </Typography>
                            <NetworkGraph data={netHistory} color={SF_COLORS.cyan} height={120} />
                        </GlassPanel>
                    </Box>
                </Grid>

                {/* Training & Logs */}
                <Grid item xs={4}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 2 }}>
                        <GlassPanel sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
                            <Typography variant="h6" color={SF_COLORS.gold} sx={{ mb: 2, fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.gold}40` }}>
                                SWARM EVOLUTION
                            </Typography>
                            <Box sx={{ flexGrow: 1, overflow: 'auto', pr: 1 }}>
                                {trainingStatus ? (
                                    <Box>
                                        <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 1.5, p: 1, bgcolor: `${SF_COLORS.bgLight}` }}>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.gold, fontFamily: '"Share Tech Mono"' }}>STATUS</Typography>
                                            <StatusIndicator status={trainingStatus.status === 'active' ? 'online' : 'offline'} />
                                        </Box>
                                        <Box sx={{ mb: 1.5 }}>
                                            <Typography variant="overline" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"', fontSize: '0.65rem' }}>CURRENT_GOAL</Typography>
                                            <Typography variant="body2" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.75rem' }}>{trainingStatus.last_goal}</Typography>
                                        </Box>

                                        {trainingStatus.swarm_metrics && (
                                            <Box sx={{ mb: 2, p: 1, border: `1px solid ${SF_COLORS.cyan}20`, bgcolor: `${SF_COLORS.cyan}05` }}>
                                                <Grid container spacing={1}>
                                                    <Grid item xs={4}>
                                                        <Typography variant="caption" sx={{ color: SF_COLORS.cyan, display: 'block', mb: 0.2, fontSize: '0.6rem' }}>EVO_SPD</Typography>
                                                        <Typography variant="body2" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.7rem' }}>{trainingStatus.swarm_metrics.evolution_speed}x</Typography>
                                                    </Grid>
                                                    <Grid item xs={4}>
                                                        <Typography variant="caption" sx={{ color: SF_COLORS.blue, display: 'block', mb: 0.2, fontSize: '0.6rem' }}>MEM_DEN</Typography>
                                                        <Typography variant="body2" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.7rem' }}>{trainingStatus.swarm_metrics.memory_density}%</Typography>
                                                    </Grid>
                                                    <Grid item xs={4}>
                                                        <Typography variant="caption" sx={{ color: SF_COLORS.gold, display: 'block', mb: 0.2, fontSize: '0.6rem' }}>ALIGN</Typography>
                                                        <Typography variant="body2" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.7rem' }}>{trainingStatus.swarm_metrics.alignment_score}</Typography>
                                                    </Grid>
                                                </Grid>
                                            </Box>
                                        )}
                                        <LogTerminal logs={trainingStatus.log_tail || []} height={100} />
                                    </Box>
                                ) : (
                                    <Typography variant="caption" sx={{ color: SF_COLORS.text, opacity: 0.5, fontFamily: '"Share Tech Mono"' }}>LOADING_EVOLUTION_DATA...</Typography>
                                )}
                            </Box>
                        </GlassPanel>

                        <GlassPanel sx={{ height: 180 }}>
                            <Typography variant="overline" color={SF_COLORS.warning} sx={{ mb: 1, display: 'block', fontFamily: '"Share Tech Mono"' }}>
                                COMPLIANCE_ALERTS.EXE
                            </Typography>
                            <Box sx={{ flexGrow: 1, overflow: 'auto', pr: 1 }}>
                                {alerts.map(alert => (
                                    <Box key={alert.id} sx={{ mb: 1, borderLeft: `2px solid ${alert.severity === 'crit' ? SF_COLORS.error : SF_COLORS.warning}`, pl: 2, py: 0.5, bgcolor: `${SF_COLORS.bgLight}` }}>
                                        <Typography variant="caption" sx={{ color: alert.severity === 'crit' ? SF_COLORS.error : SF_COLORS.warning, fontFamily: '"Share Tech Mono"', display: 'block', fontSize: '0.7rem' }}>[{alert.rule_id}] {alert.description}</Typography>
                                    </Box>
                                ))}
                                {alerts.length === 0 && <Typography variant="caption" sx={{ color: SF_COLORS.success, opacity: 0.5, fontFamily: '"Share Tech Mono"' }}>✓ NO_VIOLATIONS_DETECTED</Typography>}
                            </Box>
                        </GlassPanel>
                    </Box>
                </Grid>

                {/* Governance & Marketplace */}
                <Grid item xs={5}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 2 }}>
                        <GlassPanel sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', overflowY: 'auto', maxHeight: 'calc(100vh - 400px)' }}>
                            <Grid container spacing={1.5}>
                                <Grid item xs={6}>
                                    <EconomicWidget data={economicStatus} />
                                </Grid>
                                <Grid item xs={6}>
                                    <SovereigntyWidget data={sovereigntyStatus} />
                                </Grid>
                                <Grid item xs={8}>
                                    <MarketWidget data={marketStatus} />
                                </Grid>
                                <Grid item xs={4}>
                                    <EquilibriumWidget data={equilibrium} />
                                </Grid>
                                <Grid item xs={12}>
                                    <ConsensusWidget data={consensusStatus} />
                                </Grid>
                                <Grid item xs={12}>
                                    <TopologyGraph />
                                </Grid>
                                <Grid item xs={6}>
                                    <DiscoveryWidget capabilities={capabilities} />
                                </Grid>
                                <Grid item xs={6}>
                                    <SLAWidget agreements={agreements} />
                                </Grid>
                                <Grid item xs={12}>
                                    <AuctionWidget auctions={auctions} />
                                </Grid>
                                <Grid item xs={12}>
                                    <NeuralSynthesisWidget />
                                </Grid>
                            </Grid>
                        </GlassPanel>

                        <GlassPanel sx={{ height: 180 }}>
                            <Typography variant="overline" color={SF_COLORS.cyan} sx={{ mb: 1, display: 'block', fontFamily: '"Share Tech Mono"' }}>
                                SYSTEM RESOURCES & COSTS
                            </Typography>
                            <Grid container spacing={2}>
                                <Grid item xs={6}>
                                    <CostWidget metrics={costMetrics} />
                                </Grid>
                                <Grid item xs={6}>
                                    <Box sx={{ mb: 1.5 }}>
                                        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.65rem' }}>CPU</Typography>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"', fontSize: '0.65rem' }}>{status?.cpu_percent}%</Typography>
                                        </Box>
                                        <LinearProgress variant="determinate" value={status?.cpu_percent ?? 0} sx={{ height: 4, bgcolor: `${SF_COLORS.cyan}10`, '& .MuiLinearProgress-bar': { bgcolor: SF_COLORS.cyan } }} />
                                    </Box>
                                    <Box>
                                        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"', fontSize: '0.65rem' }}>RAM</Typography>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.blue, fontFamily: '"Share Tech Mono"', fontSize: '0.65rem' }}>{status?.ram_percent}%</Typography>
                                        </Box>
                                        <LinearProgress variant="determinate" value={status?.ram_percent ?? 0} sx={{ height: 4, bgcolor: `${SF_COLORS.blue}10`, '& .MuiLinearProgress-bar': { bgcolor: SF_COLORS.blue } }} />
                                    </Box>
                                </Grid>
                            </Grid>
                        </GlassPanel>
                    </Box>
                </Grid>
            </Grid>

            {/* ROW 4: Footer */}
            <Box sx={{ mt: 'auto', pt: 1, borderTop: `1px solid ${SF_COLORS.border}`, display: 'flex', justifyContent: 'space-between' }}>
                <Typography variant="caption" sx={{ color: SF_COLORS.text, opacity: 0.7, fontFamily: '"Share Tech Mono"' }}>VO3LK3R // COMMAND_CENTER // v1.1.0</Typography>
                <Typography variant="caption" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' }}>
                    SYNC: {lastUpdate.toLocaleTimeString()}
                </Typography>
            </Box>
        </Box>
    );
};

export default Wallboard;
