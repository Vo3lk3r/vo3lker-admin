import React from 'react';
import { Box, Typography, Grid } from '@mui/material';
import WarningIcon from '@mui/icons-material/Warning';
import BugReportIcon from '@mui/icons-material/BugReport';
import BuildIcon from '@mui/icons-material/Build';
import { GlassPanel, TechButton, SF_COLORS } from '../components/SciFiComponents';

const Incident: React.FC = () => {
    return (
        <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 3 }}>

            {/* ROW 1: Error Timeline (Histogram) */}
            <GlassPanel sx={{ height: '20%', display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, mb: 2 }}>
                    ANOMALY DETECTION // TIMELINE (24H)
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'flex-end', height: '100%', gap: 1, pb: 1 }}>
                    {[2, 5, 1, 0, 0, 8, 3, 1, 0, 12, 4, 1, 0, 2, 1, 5, 2, 0, 0, 1].map((val, i) => (
                        <Box key={i} sx={{
                            width: '5%',
                            bgcolor: val > 5 ? `${SF_COLORS.error}80` : (val > 0 ? `${SF_COLORS.warning}80` : `${SF_COLORS.blue}20`),
                            height: `${Math.max(val * 8, 5)}%`,
                            position: 'relative',
                            borderRadius: '2px 2px 0 0',
                            transition: 'height 0.3s ease',
                            '&:hover': {
                                bgcolor: val > 5 ? SF_COLORS.error : (val > 0 ? SF_COLORS.warning : SF_COLORS.blue),
                                boxShadow: `0 0 10px ${val > 5 ? SF_COLORS.error : (val > 0 ? SF_COLORS.warning : SF_COLORS.blue)}`
                            },
                            '&::after': {
                                content: '""',
                                position: 'absolute',
                                top: 0,
                                left: 0,
                                right: 0,
                                height: 2,
                                bgcolor: 'rgba(255,255,255,0.5)',
                            }
                        }} />
                    ))}
                </Box>
            </GlassPanel>

            {/* ROW 2: Trace Detail & Error Context */}
            <Grid container spacing={3} sx={{ flexGrow: 1 }}>
                {/* Trace Waterfall */}
                <Grid item xs={8}>
                    <GlassPanel sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
                        <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.blue, mb: 2, borderBottom: `1px solid ${SF_COLORS.blue}40`, pb: 1 }}>
                            TRACE ANALYSIS // ID: TRACE-003-SEMANTIC
                        </Typography>
                        <Box sx={{ fontFamily: '"Share Tech Mono", monospace', fontSize: '0.9rem', flexGrow: 1, overflow: 'auto' }}>
                            <Box sx={{ mb: 1, pl: 0, color: SF_COLORS.success, display: 'flex' }}>
                                <Box sx={{ minWidth: 80, opacity: 0.7 }}>[0ms]</Box>
                                <Box>POST /eval/run</Box>
                            </Box>
                            <Box sx={{ mb: 1, pl: 0, color: SF_COLORS.success, display: 'flex' }}>
                                <Box sx={{ minWidth: 80, opacity: 0.7 }}>[+15ms]</Box>
                                <Box sx={{ borderLeft: `1px solid ${SF_COLORS.success}`, pl: 2 }}>load_evaluators()</Box>
                            </Box>
                            <Box sx={{ mb: 1, pl: 0, color: SF_COLORS.success, display: 'flex' }}>
                                <Box sx={{ minWidth: 80, opacity: 0.7 }}>[+45ms]</Box>
                                <Box sx={{ borderLeft: `1px solid ${SF_COLORS.success}`, pl: 2 }}>data_integrity_check()</Box>
                            </Box>
                            <Box sx={{ mb: 1, pl: 0, color: SF_COLORS.error, display: 'flex' }}>
                                <Box sx={{ minWidth: 80, opacity: 0.7 }}>[+3200ms]</Box>
                                <Box sx={{ borderLeft: `1px solid ${SF_COLORS.error}`, pl: 2 }}>semantic_check() - TimeoutError</Box>
                            </Box>
                        </Box>
                    </GlassPanel>
                </Grid>

                {/* Error Context (JSON) */}
                <Grid item xs={4}>
                    <GlassPanel sx={{ height: '100%', display: 'flex', flexDirection: 'column', border: `1px solid ${SF_COLORS.error}40` }}>
                        <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.error, mb: 2 }}>
                            ERROR_DUMP
                        </Typography>
                        <Box sx={{
                            height: '100%',
                            fontFamily: '"Share Tech Mono", monospace',
                            overflow: 'auto',
                            color: SF_COLORS.error,
                            textShadow: `0 0 2px ${SF_COLORS.error}40`
                        }}>
                            <pre style={{ margin: 0 }}>
                                {`{
  "error": "TimeoutError",
  "component": "AzureOpenAI",
  "deployment": "claude-sonnet-4",
  "latency_ms": 3200,
  "retry_count": 3,
  "stack_trace": [
    "File 'runner.py', line 45",
    "File 'connector.py', line 12"
  ]
}`}
                            </pre>
                        </Box>
                    </GlassPanel>
                </Grid>
            </Grid>

            {/* ROW 3: Remediation Playbooks */}
            <GlassPanel sx={{ height: 'auto', minHeight: 100 }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, mb: 2 }}>
                    REMEDIATION PROTOCOLS
                </Typography>
                <Grid container spacing={2}>
                    <Grid item>
                        <TechButton color={SF_COLORS.warning} startIcon={<BugReportIcon />}>
                            RESTART_CONNECTOR
                        </TechButton>
                    </Grid>
                    <Grid item>
                        <TechButton color={SF_COLORS.blue} startIcon={<BuildIcon />}>
                            CHECK_API_QUOTA
                        </TechButton>
                    </Grid>
                    <Grid item>
                        <TechButton color={SF_COLORS.error} startIcon={<WarningIcon />}>
                            ESCALATE_L2
                        </TechButton>
                    </Grid>
                </Grid>
            </GlassPanel>
        </Box>
    );
};

export default Incident;
