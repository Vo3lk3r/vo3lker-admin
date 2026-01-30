import React from 'react';
import { Box, Typography, Button, keyframes } from '@mui/material';

// --- ANIMATIONS ---
const scanline = keyframes`
  0% { transform: translateY(-100%); }
  100% { transform: translateY(100%); }
`;

const pulse = keyframes`
  0% { opacity: 0.6; box-shadow: 0 0 5px currentColor; }
  50% { opacity: 1; box-shadow: 0 0 15px currentColor, 0 0 30px currentColor; }
  100% { opacity: 0.6; box-shadow: 0 0 5px currentColor; }
`;

// --- COLORS ---
export const SF_COLORS = {
    cyan: '#00f3ff',
    // magenta: '#d500f9', // DEPRECATED: Replaced by Gold/Blue scheme
    gold: '#ffd700',
    blue: '#0a84ff',
    bg: '#02040a',
    bgDeep: '#050b14',
    bgLight: 'rgba(0, 243, 255, 0.03)',
    border: 'rgba(0, 243, 255, 0.3)',
    text: '#b3e5fc',
    success: '#00e676',
    error: '#ff1744',
    warning: '#ff9100'
};

// --- COMPONENTS ---

export const SciFiContainer: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <Box sx={{
        minHeight: '100vh',
        bgcolor: SF_COLORS.bgDeep,
        color: SF_COLORS.text,
        fontFamily: '"Share Tech Mono", "Consolas", monospace',
        position: 'relative',
        overflow: 'hidden',
        backgroundImage: `
            radial-gradient(circle at 50% 50%, rgba(0, 243, 255, 0.05) 0%, transparent 50%),
            linear-gradient(0deg, rgba(0,0,0,0.8) 0%, transparent 100%)
        `,
        '&::before': {
            content: '""',
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: `
                linear-gradient(rgba(0, 243, 255, 0.03) 1px, transparent 1px),
                linear-gradient(90deg, rgba(0, 243, 255, 0.03) 1px, transparent 1px)
            `,
            backgroundSize: '40px 40px',
            pointerEvents: 'none',
            zIndex: 0
        },
        '&::after': {
            content: '""',
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            height: '20vh',
            background: `linear-gradient(180deg, ${SF_COLORS.bgDeep} 0%, transparent 100%)`,
            pointerEvents: 'none',
            zIndex: 1
        }
    }}>
        <Box sx={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: 'linear-gradient(rgba(18, 16, 16, 0) 50%, rgba(0, 0, 0, 0.25) 50%), linear-gradient(90deg, rgba(255, 0, 0, 0.06), rgba(0, 255, 0, 0.02), rgba(0, 0, 255, 0.06))',
            backgroundSize: '100% 2px, 3px 100%',
            pointerEvents: 'none',
            zIndex: 2,
            opacity: 0.4
        }} />
        <Box sx={{ position: 'relative', zIndex: 3, height: '100%' }}>
            {children}
        </Box>
    </Box>
);

export const GlassPanel: React.FC<{ children: React.ReactNode; sx?: any }> = ({ children, sx }) => (
    <Box sx={{
        bgcolor: 'rgba(2, 6, 23, 0.4)',
        backdropFilter: 'blur(8px)',
        border: `1px solid rgba(255, 255, 255, 0.05)`,
        boxShadow: '0 4px 30px rgba(0, 0, 0, 0.1)',
        borderRadius: 1,
        p: 2,
        ...sx
    }}>
        {children}
    </Box>
);

export const SciFiCard: React.FC<{ children: React.ReactNode; sx?: any }> = ({ children, sx }) => (
    <Box sx={{
        bgcolor: 'rgba(5, 11, 20, 0.8)',
        border: `1px solid ${SF_COLORS.border}`,
        position: 'relative',
        p: 2,
        '&::before': {
            content: '""',
            position: 'absolute',
            top: 0,
            left: 0,
            width: '10px',
            height: '10px',
            borderTop: `2px solid ${SF_COLORS.cyan}`,
            borderLeft: `2px solid ${SF_COLORS.cyan}`,
        },
        '&::after': {
            content: '""',
            position: 'absolute',
            bottom: 0,
            right: 0,
            width: '10px',
            height: '10px',
            borderBottom: `2px solid ${SF_COLORS.cyan}`,
            borderRight: `2px solid ${SF_COLORS.cyan}`,
        },
        ...sx
    }}>
        {children}
    </Box>
);

export const SciFiHeader: React.FC<{ title: string; subtitle?: string }> = ({ title, subtitle }) => (
    <Box sx={{ mb: 2, borderBottom: `1px solid ${SF_COLORS.border}`, pb: 1 }}>
        <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, textTransform: 'uppercase' }}>
            {title}
        </Typography>
        {subtitle && (
            <Typography variant="caption" sx={{ color: SF_COLORS.cyan, opacity: 0.8 }}>
                {subtitle.toUpperCase()}
            </Typography>
        )}
    </Box>
);

export const MetricCard: React.FC<{
    label: string;
    value: string | number;
    unit?: string;
    trend?: 'up' | 'down' | 'stable';
    color?: string;
}> = ({ label, value, unit, color = SF_COLORS.cyan }) => (
    <Box sx={{
        bgcolor: 'rgba(0, 10, 20, 0.6)',
        border: `1px solid ${color}40`,
        p: 2,
        position: 'relative',
        overflow: 'hidden',
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        '&::before': {
            content: '""',
            position: 'absolute',
            top: 0,
            left: 0,
            width: '2px',
            height: '100%',
            bgcolor: color,
            boxShadow: `0 0 10px ${color}`
        }
    }}>
        <Typography variant="caption" sx={{ color: `${color}80`, letterSpacing: '0.1em' }}>{label.toUpperCase()}</Typography>
        <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1 }}>
            <Typography variant="h4" sx={{
                fontFamily: '"Share Tech Mono"',
                color: '#fff',
                textShadow: `0 0 10px ${color}80`
            }}>
                {value}
            </Typography>
            {unit && <Typography variant="body2" sx={{ color: `${color}80` }}>{unit}</Typography>}
        </Box>
        {/* Simple Graph Line */}
        <Box sx={{
            height: 20,
            mt: 1,
            borderBottom: `1px solid ${color}30`,
            display: 'flex',
            alignItems: 'flex-end',
            gap: 0.5
        }}>
            {[...Array(10)].map((_, i) => (
                <Box key={i} sx={{
                    flex: 1,
                    bgcolor: `${color}40`,
                    height: `${Math.random() * 100}%`
                }} />
            ))}
        </Box>
    </Box>
);

export const StatusBadge: React.FC<{ status?: string }> = ({ status = "ALL SYSTEMS NORMAL" }) => (
    <Box sx={{
        width: 160,
        height: 160,
        borderRadius: '50%',
        border: `2px solid ${SF_COLORS.gold}`,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        position: 'relative',
        boxShadow: `0 0 20px ${SF_COLORS.gold}40, inset 0 0 20px ${SF_COLORS.gold}20`,
        bgcolor: 'rgba(0,0,0,0.5)',
        '&::before': {
            content: '""',
            position: 'absolute',
            top: -5,
            left: -5,
            right: -5,
            bottom: -5,
            borderRadius: '50%',
            border: `1px dashed ${SF_COLORS.gold}60`,
            animation: 'spin 10s linear infinite'
        }
    }}>
        <Typography variant="h3" sx={{
            fontFamily: '"Share Tech Mono"',
            color: SF_COLORS.gold,
            fontWeight: 'bold',
            textShadow: `0 0 10px ${SF_COLORS.gold}`
        }}>V3</Typography>
        <Typography variant="caption" sx={{
            color: SF_COLORS.success,
            mt: 1,
            textAlign: 'center',
            fontSize: '0.7rem',
            maxWidth: '80%'
        }}>
            {status}
        </Typography>
    </Box>
);



export const NetworkGraph: React.FC<{ data: number[], color?: string, height?: number }> = ({ data, color = SF_COLORS.cyan, height = 100 }) => {
    // Normalize data to fit height
    const max = Math.max(...data, 100);
    const points = data.map((val, i) => {
        const x = (i / (data.length - 1)) * 100;
        const y = 100 - (val / max) * 100;
        return `${x},${y}`;
    }).join(' ');

    return (
        <Box sx={{
            height,
            width: '100%',
            position: 'relative',
            bgcolor: `${color}05`,
            border: `1px solid ${color}20`,
            overflow: 'hidden'
        }}>
            <svg viewBox="0 0 100 100" preserveAspectRatio="none" style={{ width: '100%', height: '100%' }}>
                <defs>
                    <linearGradient id={`grad-${color}`} x1="0" x2="0" y1="0" y2="1">
                        <stop offset="0%" stopColor={color} stopOpacity="0.4" />
                        <stop offset="100%" stopColor={color} stopOpacity="0" />
                    </linearGradient>
                </defs>
                <polygon points={`0,100 ${points} 100,100`} fill={`url(#grad-${color})`} />
                <polyline points={points} fill="none" stroke={color} strokeWidth="1" vectorEffect="non-scaling-stroke" />
            </svg>
            <Box sx={{
                position: 'absolute',
                top: 0,
                left: 0,
                right: 0,
                bottom: 0,
                background: `linear-gradient(90deg, transparent 95%, ${color}40 100%)`,
                backgroundSize: '10% 100%',
                animation: `${scanline} 2s linear infinite`,
                opacity: 0.2
            }} />
        </Box>
    );
};

export const LogTerminal: React.FC<{ logs: string[], height?: number | string }> = ({ logs, height = 200 }) => (
    <Box sx={{
        height,
        bgcolor: 'black',
        border: `1px solid ${SF_COLORS.text}40`,
        p: 1,
        fontFamily: '"Share Tech Mono", monospace',
        fontSize: '0.8rem',
        overflow: 'hidden',
        position: 'relative',
        display: 'flex',
        flexDirection: 'column-reverse' // Newest at bottom
    }}>
        <Box sx={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            background: `repeating-linear-gradient(
                0deg,
                transparent 0px,
                transparent 1px,
                ${SF_COLORS.text}05 2px
            )`,
            pointerEvents: 'none',
            zIndex: 1
        }} />
        <Box sx={{ zIndex: 0 }}>
            {logs.map((log, i) => (
                <Typography key={i} variant="caption" display="block" sx={{
                    color: log.includes('ERROR') ? SF_COLORS.error : (log.includes('WARN') ? SF_COLORS.warning : SF_COLORS.text),
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    opacity: 1 - (i * 0.1), // Fade out older logs
                    textShadow: `0 0 2px ${SF_COLORS.text}40`
                }}>
                    {log}
                </Typography>
            ))}
        </Box>
    </Box>
);

export const StatusIndicator: React.FC<{ status: 'online' | 'offline' | 'warning' | 'active' }> = ({ status }) => {
    let color = SF_COLORS.text;
    if (status === 'online' || status === 'active') color = SF_COLORS.success;
    if (status === 'offline') color = SF_COLORS.error;
    if (status === 'warning') color = SF_COLORS.warning;

    return (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Box sx={{
                width: 12,
                height: 12,
                bgcolor: color,
                borderRadius: '50%',
                boxShadow: `0 0 10px ${color}, 0 0 20px ${color}`,
                animation: `${pulse} 2s infinite`
            }} />
            <Typography variant="caption" sx={{ color: color, letterSpacing: '0.1em' }}>
                {status.toUpperCase()}
            </Typography>
        </Box>
    );
};

export const TechButton: React.FC<any> = ({ children, color = SF_COLORS.cyan, sx, ...props }) => (
    <Button
        variant="outlined"
        sx={{
            borderColor: color,
            color: color,
            borderRadius: 0,
            fontFamily: '"Share Tech Mono", monospace',
            position: 'relative',
            overflow: 'hidden',
            transition: 'all 0.3s',
            '&:hover': {
                bgcolor: `${color}20`,
                boxShadow: `0 0 15px ${color}`,
                borderColor: '#fff',
                color: '#fff'
            },
            '&::before': {
                content: '""',
                position: 'absolute',
                top: 0,
                left: '-100%',
                width: '100%',
                height: '100%',
                background: `linear-gradient(90deg, transparent, ${color}40, transparent)`,
                transition: 'left 0.5s'
            },
            '&:hover::before': {
                left: '100%'
            },
            clipPath: 'polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px)',
            ...sx
        }}
        {...props}
    >
        {children}
    </Button>
);
