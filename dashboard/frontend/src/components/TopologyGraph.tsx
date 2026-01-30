import React, { useEffect, useState, useRef, useCallback } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { Box, CircularProgress, Typography, Tooltip, IconButton } from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import CenterFocusStrongIcon from '@mui/icons-material/CenterFocusStrong';
import { getTopology } from '../api';
import { SF_COLORS, GlassPanel } from './SciFiComponents';
import { TopologyData, TopologyNode } from '../types';

const TopologyGraph: React.FC = () => {
    const [data, setData] = useState<TopologyData | null>(null);
    const [loading, setLoading] = useState(true);
    const [dimensions, setDimensions] = useState({ width: 800, height: 500 });
    const [hoverNode, setHoverNode] = useState<any>(null);
    const [selectedNode, setSelectedNode] = useState<any>(null);
    const fgRef = useRef<any>();
    const containerRef = useRef<HTMLDivElement>(null);

    const updateDimensions = useCallback(() => {
        if (containerRef.current) {
            setDimensions({
                width: containerRef.current.clientWidth,
                height: containerRef.current.clientHeight
            });
        }
    }, []);

    const fetchTopology = async () => {
        try {
            const response = await getTopology();
            setData(response.data);
            setLoading(false);
        } catch (error) {
            console.error('Error fetching topology:', error);
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchTopology();
        const interval = setInterval(fetchTopology, 30000);

        updateDimensions();
        window.addEventListener('resize', updateDimensions);

        return () => {
            clearInterval(interval);
            window.removeEventListener('resize', updateDimensions);
        };
    }, [updateDimensions]);

    const handleNodeClick = (node: any) => {
        setSelectedNode(node);
        // Center view on node
        fgRef.current.centerAt(node.x, node.y, 1000);
        fgRef.current.zoom(2, 1000);
    };

    const resetView = () => {
        fgRef.current.zoomToFit(400);
        setSelectedNode(null);
    };

    if (loading) {
        return (
            <Box ref={containerRef} sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', minHeight: '400px' }}>
                <CircularProgress sx={{ color: SF_COLORS.cyan }} />
            </Box>
        );
    }

    if (!data || data.nodes.length === 0) {
        return (
            <Box ref={containerRef} sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%', minHeight: '400px' }}>
                <Typography color={SF_COLORS.text}>NO TOPOLOGY DATA AVAILABLE</Typography>
            </Box>
        );
    }

    return (
        <Box ref={containerRef} sx={{ height: '100%', minHeight: '500px' }}>
            <GlassPanel sx={{ p: 0, height: '100%', overflow: 'hidden', position: 'relative', border: `1px solid ${SF_COLORS.cyan}40` }}>
                {/* Overlay Header */}
                <Box sx={{ position: 'absolute', top: 10, left: 10, zIndex: 1, pointerEvents: 'none' }}>
                    <Typography variant="caption" sx={{ color: SF_COLORS.cyan, fontFamily: 'Share Tech Mono', textShadow: `0 0 5px ${SF_COLORS.cyan}`, display: 'block' }}>
                        SYSTEM // SWARM_TOPOLOGY_ACTIVE
                    </Typography>
                    <Typography variant="caption" sx={{ color: SF_COLORS.gold, opacity: 0.8, fontSize: '0.6rem' }}>
                        NODES: {data.nodes.length} // EDGES: {data.links.length}
                    </Typography>
                </Box>

                {/* Controls */}
                <Box sx={{ position: 'absolute', top: 10, right: 10, zIndex: 1, display: 'flex', gap: 1, bgcolor: 'rgba(0,0,0,0.4)', borderRadius: 1, p: 0.5 }}>
                    <Tooltip title="Refresh">
                        <IconButton size="small" onClick={fetchTopology} sx={{ color: SF_COLORS.cyan }}>
                            <RefreshIcon fontSize="small" />
                        </IconButton>
                    </Tooltip>
                    <Tooltip title="Reset View">
                        <IconButton size="small" onClick={resetView} sx={{ color: SF_COLORS.cyan }}>
                            <CenterFocusStrongIcon fontSize="small" />
                        </IconButton>
                    </Tooltip>
                </Box>

                {/* Selected Node Info */}
                {selectedNode && (
                    <Box sx={{
                        position: 'absolute',
                        bottom: 10,
                        left: 10,
                        zIndex: 1,
                        bgcolor: 'rgba(5, 11, 20, 0.9)',
                        border: `1px solid ${SF_COLORS.gold}`,
                        p: 1.5,
                        maxWidth: '250px',
                        pointerEvents: 'auto'
                    }}>
                        <Typography variant="subtitle2" sx={{ color: SF_COLORS.gold, fontFamily: 'Share Tech Mono' }}>
                            NODE: {selectedNode.label}
                        </Typography>
                        <Typography variant="caption" sx={{ color: SF_COLORS.text, display: 'block', mb: 1 }}>
                            TYPE: {selectedNode.group?.toUpperCase() || 'UNKNOWN'}
                        </Typography>
                        <Box sx={{ borderTop: `1px solid ${SF_COLORS.gold}40`, pt: 1 }}>
                            <Typography variant="caption" sx={{ color: SF_COLORS.cyan }}>
                                ID: {selectedNode.id}
                            </Typography>
                        </Box>
                    </Box>
                )}

                <ForceGraph2D
                    ref={fgRef}
                    graphData={data}
                    width={dimensions.width}
                    height={dimensions.height}
                    backgroundColor="rgba(0,0,0,0)"
                    nodeLabel="label"
                    onNodeClick={handleNodeClick}
                    onNodeHover={setHoverNode}
                    linkDirectionalParticles={2}
                    linkDirectionalParticleSpeed={d => (hoverNode && (d.source === hoverNode || d.target === hoverNode)) ? 0.02 : 0.005}
                    linkDirectionalParticleWidth={d => (hoverNode && (d.source === hoverNode || d.target === hoverNode)) ? 4 : 2}
                    nodeCanvasObject={(node: any, ctx, globalScale) => {
                        const n = node as TopologyNode;
                        const label = n.label;
                        const isHovered = node === hoverNode;
                        const isSelected = node === selectedNode;

                        const fontSize = (isHovered ? 14 : 12) / globalScale;
                        ctx.font = `${fontSize}px "Share Tech Mono"`;
                        const textWidth = ctx.measureText(label).width;
                        const bckgDimensions = [textWidth, fontSize].map(num => num + fontSize * 0.4);

                        // Draw node background
                        ctx.fillStyle = isSelected ? 'rgba(255, 215, 0, 0.2)' : (isHovered ? 'rgba(0, 243, 255, 0.2)' : 'rgba(0, 0, 0, 0.6)');
                        ctx.beginPath();
                        ctx.roundRect((n.x || 0) - bckgDimensions[0] / 2, (n.y || 0) - bckgDimensions[1] / 2, bckgDimensions[0], bckgDimensions[1], 2);
                        ctx.fill();

                        // Draw border
                        ctx.strokeStyle = isSelected ? SF_COLORS.gold : (isHovered ? SF_COLORS.cyan : `${SF_COLORS.cyan}40`);
                        ctx.lineWidth = 1 / globalScale;
                        ctx.stroke();

                        // Draw text
                        ctx.textAlign = 'center';
                        ctx.textBaseline = 'middle';
                        ctx.fillStyle = isSelected ? SF_COLORS.gold : (isHovered ? SF_COLORS.cyan : (n.color || SF_COLORS.cyan));
                        ctx.fillText(label, n.x || 0, n.y || 0);

                        // Glow effect for hovered/selected
                        if (isHovered || isSelected) {
                            ctx.shadowColor = isSelected ? SF_COLORS.gold : SF_COLORS.cyan;
                            ctx.shadowBlur = 10 / globalScale;
                            ctx.fillText(label, n.x || 0, n.y || 0);
                            ctx.shadowBlur = 0;
                        }

                        (node as any).__bckgDimensions = bckgDimensions;
                    }}
                    nodePointerAreaPaint={(node: any, color, ctx) => {
                        ctx.fillStyle = color;
                        const bckgDimensions = (node as any).__bckgDimensions;
                        const n = node as TopologyNode;
                        bckgDimensions && ctx.fillRect((n.x || 0) - bckgDimensions[0] / 2, (n.y || 0) - bckgDimensions[1] / 2, bckgDimensions[0], bckgDimensions[1]);
                    }}
                    linkColor={d => {
                        const isRelated = hoverNode && (d.source === hoverNode || d.target === hoverNode);
                        return isRelated ? SF_COLORS.cyan : `${SF_COLORS.cyan}20`;
                    }}
                    linkWidth={d => (hoverNode && (d.source === hoverNode || d.target === hoverNode)) ? 2 : 1}
                />
            </GlassPanel>
        </Box>
    );
};

export default TopologyGraph;
