import React, { useEffect, useState } from 'react';
import { Box, Typography, LinearProgress } from '@mui/material';
import Grid from '@mui/material/Grid';
import { getSystemStatus, getAgents, getEvalMetrics, getComplianceAlerts, getSystemLogs, getCostMetrics } from '../api';
import { SystemStatus, Agent, EvalMetrics, ComplianceAlert, CostMetrics } from '../types';
import { GlassPanel, SF_COLORS, StatusIndicator, MetricCard, NetworkGraph, LogTerminal } from '../components/SciFiComponents';
import { CostWidget } from '../components/CostWidget';

const Wallboard: React.FC = () => {
    const [status, setStatus] = useState<SystemStatus | null>(null);
    const [agents, setAgents] = useState<Agent[]>([]);
    const [metrics, setMetrics] = useState<EvalMetrics | null>(null);
    const [costMetrics, setCostMetrics] = useState<CostMetrics | null>(null);
    const [alerts, setAlerts] = useState<ComplianceAlert[]>([]);
    const [logs, setLogs] = useState<string[]>([]);
    const [netHistory, setNetHistory] = useState<number[]>(new Array(30).fill(0));
    const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

    const fetchData = async () => {
        try {
            const [s, a, m, c, l, cm] = await Promise.all([
                getSystemStatus(),
                getAgents(),
                getEvalMetrics(),
                getComplianceAlerts(),
                getSystemLogs(),
                getCostMetrics()
            ]);
            setStatus(s.data);
            setAgents(a.data);
            setMetrics(m);
            setAlerts(c.data);
            setLogs(prev => [...l.data, ...prev].slice(0, 50));
            setCostMetrics(cm);
            setNetHistory(prev => [...prev.slice(1), s.data.net_mbps]);
            setLastUpdate(new Date());
        } catch (error) {
            console.error("Failed to fetch dashboard data", error);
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
            <Grid container spacing={3} sx={{ mb: 3 }}>
                <Grid item xs={3}>
                    <MetricCard
                        label="NET TRAFFIC"
                        value={status?.net_mbps ?? 0}
                        unit="MBPS"
                        color={SF_COLORS.cyan}
                    />
                </Grid>
                <Grid item xs={3}>
                    <MetricCard
                        label="EVAL PASS RATE"
                        value={`${metrics?.pass_rate ?? '--'}%`}
                        color={metrics?.pass_rate && metrics.pass_rate < 70 ? SF_COLORS.error : SF_COLORS.blue}
                    />
                </Grid>
                <Grid item xs={3}>
                    <MetricCard
                        label="P95 LATENCY"
                        value={metrics?.p95_latency_ms ?? '--'}
                        unit="ms"
                        color={metrics?.p95_latency_ms && metrics.p95_latency_ms > 47.85 ? SF_COLORS.warning : SF_COLORS.gold}
                    />
                </Grid>
                <Grid item xs={3}>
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
                <Grid item xs={4}>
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
                                NETWORK TRAFFIC (REAL-TIME)
                            </Typography>
                            <NetworkGraph data={netHistory} color={SF_COLORS.cyan} height={120} />
                        </GlassPanel>
                    </Box>
                </Grid>

                {/* Compliance & Logs */}
                <Grid item xs={4}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', gap: 2 }}>
                        <GlassPanel sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column' }}>
                            <Typography variant="h6" color={SF_COLORS.warning} sx={{ mb: 2, fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.warning}40` }}>
                                COMPLIANCE ALERTS
                            </Typography>
                            <Box sx={{ flexGrow: 1, overflow: 'auto', pr: 1 }}>
                                {alerts.map(alert => (
                                    <Box key={alert.id} sx={{ mb: 1, borderLeft: `2px solid ${alert.severity === 'crit' ? SF_COLORS.error : SF_COLORS.warning}`, pl: 2, py: 0.5, bgcolor: `${SF_COLORS.bgLight}` }}>
                                        <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                                            <Typography variant="caption" sx={{ color: alert.severity === 'crit' ? SF_COLORS.error : SF_COLORS.warning, fontFamily: '"Share Tech Mono"' }}>[{alert.rule_id}]</Typography>
                                            <Typography variant="caption" sx={{ color: SF_COLORS.text, opacity: 0.7, fontFamily: '"Share Tech Mono"' }}>{new Date(alert.timestamp).toLocaleTimeString()}</Typography>
                                        </Box>
                                        <Typography variant="body2" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>{alert.description}</Typography>
                                    </Box>
                                ))}
                                {alerts.length === 0 && (
                                    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', flexDirection: 'column', opacity: 0.5 }}>
                                        <Typography variant="h2" sx={{ color: SF_COLORS.success, fontFamily: '"Share Tech Mono"' }}>✓</Typography>
                                        <Typography variant="overline" sx={{ color: SF_COLORS.success, fontFamily: '"Share Tech Mono"' }}>ALL SYSTEMS NOMINAL</Typography>
                                    </Box>
                                )}
                            </Box>
                        </GlassPanel>

                        <GlassPanel sx={{ height: 180 }}>
                            <Typography variant="overline" color={SF_COLORS.text} sx={{ mb: 1, display: 'block', fontFamily: '"Share Tech Mono"' }}>
                                SYSTEM_LOGS.EXE
                            </Typography>
                            <LogTerminal logs={logs} height={120} />
                        </GlassPanel>
                    </Box>
                </Grid>

                {/* System Resources */}
                <Grid item xs={4}>
                    <GlassPanel sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                        <Typography variant="h6" color={SF_COLORS.cyan} sx={{ mb: 2, fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.cyan}40` }}>
                            SYSTEM RESOURCES
                        </Typography>

                        {/* Cost Widget Integration */}
                        <Box sx={{ mb: 3 }}>
                            <CostWidget metrics={costMetrics} />
                        </Box>

                        <Box sx={{ mb: 4 }}>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                                <Typography variant="overline" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>CPU CORE 0-3</Typography>
                                <Typography variant="caption" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' }}>{status?.cpu_percent}%</Typography>
                            </Box>
                            <LinearProgress variant="determinate" value={status?.cpu_percent ?? 0} sx={{
                                height: 8,
                                bgcolor: `${SF_COLORS.cyan}20`,
                                '& .MuiLinearProgress-bar': { bgcolor: status?.cpu_percent && status.cpu_percent > 90 ? SF_COLORS.error : SF_COLORS.cyan }
                            }} />
                        </Box>
                        <Box sx={{ mb: 4 }}>
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 0.5 }}>
                                <Typography variant="overline" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>MEMORY BANK</Typography>
                                <Typography variant="caption" sx={{ color: SF_COLORS.blue, fontFamily: '"Share Tech Mono"' }}>{status?.ram_percent}%</Typography>
                            </Box>
                            <LinearProgress variant="determinate" value={status?.ram_percent ?? 0} sx={{
                                height: 8,
                                bgcolor: `${SF_COLORS.blue}20`,
                                '& .MuiLinearProgress-bar': { bgcolor: status?.ram_percent && status.ram_percent > 85 ? SF_COLORS.warning : SF_COLORS.blue }
                            }} />
                        </Box>
                        <Grid container spacing={2} sx={{ mt: 2 }}>
                            <Grid item xs={6}>
                                <Typography variant="overline" sx={{ color: SF_COLORS.text, display: 'block', fontFamily: '"Share Tech Mono"' }}>UPTIME</Typography>
                                <Typography variant="h5" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>{status ? (status.uptime_seconds / 3600).toFixed(1) : '--'}<span style={{ fontSize: '0.6em' }}>H</span></Typography>
                            </Grid>
                            <Grid item xs={6}>
                                <Typography variant="overline" sx={{ color: SF_COLORS.text, display: 'block', fontFamily: '"Share Tech Mono"' }}>TERMINALS</Typography>
                                <Typography variant="h5" sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>{status?.active_terminals ?? '--'}</Typography>
                            </Grid>
                        </Grid>
                    </GlassPanel>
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
