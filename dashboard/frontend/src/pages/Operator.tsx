import React, { useState, useEffect, useRef } from 'react';
import { Box, Typography, Dialog, DialogTitle, DialogContent, DialogActions } from '@mui/material';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import DeleteIcon from '@mui/icons-material/Delete';
import { TechButton, SF_COLORS, GlassPanel, StatusBadge } from '../components/SciFiComponents';
import api from '../api';

const Operator: React.FC = () => {
    const [openDialog, setOpenDialog] = useState<string | null>(null);
    const [logs, setLogs] = useState<string[]>([
        "root@vo3lkr:~$ systemctl status vo3lkr-agent",
        "● vo3lkr-agent.service - VO3LK3R Automation Agent",
        "Loaded: loaded (/etc/systemd/system/vo3lkr-agent.service; enabled; vendor preset: enabled)",
        "Active: active (running) since Mon 2026-01-22 08:00:00 UTC; 4h 2min ago",
        "Main PID: 1337 (python3)",
        "root@vo3lkr:~$ tail -f /var/log/vo3lkr/agent.log"
    ]);
    const logEndRef = useRef<HTMLDivElement>(null);

    // Fetch real traces/logs
    useEffect(() => {
        const fetchTraces = async () => {
            try {
                const response = await api.get('/traces/recent');
                if (response.data && Array.isArray(response.data)) {
                    const newLogs = response.data.map((trace: any) => {
                        const timestamp = new Date().toLocaleTimeString();
                        const level = trace.status === 'error' ? 'ERROR' : 'INFO';
                        return `[${timestamp}] [${level}] [${trace.name}] Status: ${trace.status.toUpperCase()} (${trace.duration_ms}ms)`;
                    });

                    // Deduplicate or just append? For now, append unique ones or just refresh the view.
                    // To simulate a stream, we might just pick one at random or add all if they are new.
                    // Given the backend returns static list for now, let's just add one random one from the list to simulate activity if list is static.
                    // In a real system, we'd check IDs.

                    if (newLogs.length > 0) {
                        const randomLog = newLogs[Math.floor(Math.random() * newLogs.length)];
                        setLogs(prev => {
                            const updated = [...prev, randomLog];
                            if (updated.length > 50) return updated.slice(updated.length - 50);
                            return updated;
                        });
                    }
                }
            } catch (error) {
                console.error("Failed to fetch traces", error);
            }
        };

        const interval = setInterval(fetchTraces, 2000);
        return () => clearInterval(interval);
    }, []);

    useEffect(() => {
        logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs]);

    const handleAction = (action: string) => {
        console.log(`Executing ${action}`);
        setLogs(prev => [...prev, `> EXECUTING COMMAND: ${action.toUpperCase()}...`]);
        setOpenDialog(null);
        setTimeout(() => {
            setLogs(prev => [...prev, `> ${action.toUpperCase()} COMPLETED SUCCESSFULLY.`]);
        }, 1000);
    };

    return (
        <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', gap: 3 }}>

            {/* ROW 1: Command Palette */}
            <GlassPanel sx={{ mb: 0 }}>
                <Typography variant="h6" color={SF_COLORS.text} sx={{ mb: 2, fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.border}` }}>
                    COMMAND INTERFACE
                </Typography>
                <Box component="div" sx={{ display: 'flex', gap: 2 }}>
                    <Box component="div">
                        <TechButton
                            startIcon={<PlayArrowIcon />}
                            onClick={() => setOpenDialog('autopilot')}
                            color={SF_COLORS.cyan}
                        >
                            INIT_AUTOPILOT
                        </TechButton>
                    </Box>
                    <Box component="div">
                        <TechButton
                            startIcon={<CheckCircleIcon />}
                            onClick={() => setOpenDialog('verify')}
                            color={SF_COLORS.success}
                        >
                            RUN_VERIFY
                        </TechButton>
                    </Box>
                    <Box component="div">
                        <TechButton
                            startIcon={<DeleteIcon />}
                            onClick={() => setOpenDialog('prune')}
                            color={SF_COLORS.error}
                        >
                            PURGE_CACHE
                        </TechButton>
                    </Box>
                </Box>
            </GlassPanel>

            {/* ROW 2: Terminal Output */}
            <GlassPanel sx={{ flexGrow: 1, display: 'flex', flexDirection: 'column', p: 0, overflow: 'hidden' }}>
                <Box sx={{
                    p: 1,
                    borderBottom: `1px solid ${SF_COLORS.border}`,
                    bgcolor: `${SF_COLORS.bgDeep}`,
                    display: 'flex',
                    justifyContent: 'space-between'
                }}>
                    <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.cyan }}>
                        SYSTEM_LOG // STREAM
                    </Typography>
                    <StatusBadge status="LIVE" />
                </Box>
                <Box sx={{
                    p: 2,
                    bgcolor: 'rgba(0,0,0,0.8)',
                    flexGrow: 1,
                    overflow: 'auto',
                    fontFamily: '"Share Tech Mono", monospace',
                    color: SF_COLORS.text
                }}>
                    {logs.map((log, i) => (
                        <Box key={i} sx={{
                            mb: 0.5,
                            color: log.includes('[WARN]') ? SF_COLORS.warning :
                                log.includes('[ERROR]') ? SF_COLORS.error :
                                    log.includes('root@') ? SF_COLORS.cyan :
                                        SF_COLORS.text
                        }}>
                            {log}
                        </Box>
                    ))}
                    <div ref={logEndRef} />
                    <Typography variant="body1" sx={{ mt: 1, animation: 'blink 1s infinite', color: SF_COLORS.cyan }}>_</Typography>
                </Box>
            </GlassPanel>

            {/* Dialogs */}
            <Dialog
                open={openDialog === 'autopilot'}
                onClose={() => setOpenDialog(null)}
                PaperProps={{ sx: { bgcolor: SF_COLORS.bg, border: `1px solid ${SF_COLORS.cyan}`, color: SF_COLORS.text } }}
            >
                <DialogTitle sx={{ fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.border}` }}>
                    CONFIRM LAUNCH SEQUENCE
                </DialogTitle>
                <DialogContent sx={{ mt: 2 }}>
                    <Typography>TARGET: Full System Automation</Typography>
                    <Typography color={SF_COLORS.error} sx={{ mt: 1 }}>WARNING: ACTION IRREVERSIBLE</Typography>
                </DialogContent>
                <DialogActions>
                    <TechButton onClick={() => setOpenDialog(null)} color={SF_COLORS.text}>CANCEL</TechButton>
                    <TechButton onClick={() => handleAction('autopilot')} color={SF_COLORS.success}>EXECUTE</TechButton>
                </DialogActions>
            </Dialog>

            <Dialog
                open={openDialog === 'verify'}
                onClose={() => setOpenDialog(null)}
                PaperProps={{ sx: { bgcolor: SF_COLORS.bg, border: `1px solid ${SF_COLORS.success}`, color: SF_COLORS.text } }}
            >
                <DialogTitle sx={{ fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.border}` }}>
                    CONFIRM VERIFICATION
                </DialogTitle>
                <DialogContent sx={{ mt: 2 }}>
                    <Typography>Run full system diagnostic and compliance check?</Typography>
                </DialogContent>
                <DialogActions>
                    <TechButton onClick={() => setOpenDialog(null)} color={SF_COLORS.text}>CANCEL</TechButton>
                    <TechButton onClick={() => handleAction('verify')} color={SF_COLORS.success}>RUN</TechButton>
                </DialogActions>
            </Dialog>

            <Dialog
                open={openDialog === 'prune'}
                onClose={() => setOpenDialog(null)}
                PaperProps={{ sx: { bgcolor: SF_COLORS.bg, border: `1px solid ${SF_COLORS.error}`, color: SF_COLORS.text } }}
            >
                <DialogTitle sx={{ fontFamily: '"Share Tech Mono"', borderBottom: `1px solid ${SF_COLORS.border}` }}>
                    CONFIRM PURGE
                </DialogTitle>
                <DialogContent sx={{ mt: 2 }}>
                    <Typography>TARGET: .cache, __pycache__</Typography>
                    <Typography color={SF_COLORS.error} sx={{ mt: 1 }}>STATUS: DESTRUCTIVE ACTION</Typography>
                </DialogContent>
                <DialogActions>
                    <TechButton onClick={() => setOpenDialog(null)} color={SF_COLORS.text}>ABORT</TechButton>
                    <TechButton onClick={() => handleAction('prune')} color={SF_COLORS.error}>PURGE</TechButton>
                </DialogActions>
            </Dialog>
        </Box>
    );
};

export default Operator;
