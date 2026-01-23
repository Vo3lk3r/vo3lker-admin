import React from 'react';
import { Box, Grid, Typography } from '@mui/material';
import DescriptionIcon from '@mui/icons-material/Description';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import DownloadIcon from '@mui/icons-material/Download';
import { GlassPanel, TechButton, SF_COLORS } from '../components/SciFiComponents';

const Review: React.FC = () => {
    return (
        <Box sx={{ p: 2, height: '100%', display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Typography variant="h4" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, mb: 1 }}>
                MISSION DEBRIEF // ARTIFACTS
            </Typography>

            {/* ROW 1: Report Gallery */}
            <GlassPanel sx={{ height: '30%', display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.blue, mb: 2 }}>
                    GENERATED REPORTS
                </Typography>
                <Grid container spacing={2}>
                    {['report_2026-01-22_0800.pdf', 'audit_trail_v2.json', 'compliance_snapshot.zip'].map((file) => (
                        <Grid item xs={12} md={4} key={file}>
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
                        </Grid>
                    ))}
                </Grid>
            </GlassPanel>

            {/* ROW 2: Manifest Diff Viewer */}
            <GlassPanel sx={{ flexGrow: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, mb: 2 }}>
                    MANIFEST DIFF // v1.1.0 vs v1.0.9
                </Typography>
                <Box sx={{
                    flexGrow: 1,
                    bgcolor: 'rgba(0,0,0,0.6)',
                    border: `1px solid ${SF_COLORS.border}`,
                    p: 2,
                    fontFamily: 'Share Tech Mono, monospace',
                    overflow: 'auto',
                    fontSize: '0.9rem'
                }}>
                    <Grid container spacing={0}>
                        <Grid item xs={6} sx={{ borderRight: `1px solid ${SF_COLORS.border}`, pr: 1 }}>
                            <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', display: 'block', mb: 1, opacity: 0.5, color: SF_COLORS.text }}>v1.0.9 (PREVIOUS)</Typography>
                            <Box sx={{ color: '#aaa' }}>
                                <div>"sha256": "e3b0c442...",</div>
                                <div>"files": 142,</div>
                                <div style={{ backgroundColor: `${SF_COLORS.error}20`, color: SF_COLORS.error }}>- "module": "legacy_auth"</div>
                            </Box>
                        </Grid>
                        <Grid item xs={6} sx={{ pl: 1 }}>
                            <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', display: 'block', mb: 1, opacity: 0.5, color: SF_COLORS.text }}>v1.1.0 (CURRENT)</Typography>
                            <Box sx={{ color: '#fff' }}>
                                <div>"sha256": "8a9f2b11...",</div>
                                <div>"files": 145,</div>
                                <div style={{ backgroundColor: `${SF_COLORS.success}20`, color: SF_COLORS.success }}>+ "module": "oauth2_flow"</div>
                            </Box>
                        </Grid>
                    </Grid>
                </Box>
            </GlassPanel>

            {/* ROW 3: Approval Gates */}
            <GlassPanel sx={{ height: 'auto' }}>
                <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.gold, mb: 2 }}>
                    DEPLOYMENT GATES
                </Typography>
                <Grid container alignItems="center" justifyContent="space-between">
                    <Grid item>
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <CheckCircleOutlineIcon sx={{ color: SF_COLORS.success }} />
                            <Typography variant="h6" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.success }}>ALL CHECKS PASSED</Typography>
                        </Box>
                        <Typography variant="body2" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text, ml: 4 }}>System ready for immediate deployment.</Typography>
                    </Grid>
                    <Grid item>
                        <Box sx={{ display: 'flex', gap: 2 }}>
                            <TechButton color={SF_COLORS.success} sx={{ minWidth: 150 }}>
                                APPROVE RELEASE
                            </TechButton>
                            <TechButton color={SF_COLORS.error} sx={{ minWidth: 150 }}>
                                REJECT
                            </TechButton>
                        </Box>
                    </Grid>
                </Grid>
            </GlassPanel>
        </Box>
    );
};

export default Review;
