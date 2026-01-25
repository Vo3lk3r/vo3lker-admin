import React, { useEffect, useState } from 'react';
import { Box, Typography, TextField, Button, List, ListItem, ListItemText, IconButton, Tooltip, Chip, Accordion, AccordionSummary, AccordionDetails, ToggleButtonGroup, ToggleButton, Table, TableHead, TableRow, TableCell, TableBody } from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import DownloadIcon from '@mui/icons-material/Download';
import { GlassPanel, SF_COLORS } from '../components/SciFiComponents';
import { MemoryItem } from '../types';
import { searchMemory, addMemory } from '../api';

const MemoryExplorer: React.FC = () => {
  const [query, setQuery] = useState('');
  const [limit, setLimit] = useState(8);
  const [results, setResults] = useState<MemoryItem[]>([]);
  const [newText, setNewText] = useState('');
  const [statusMsg, setStatusMsg] = useState<string>('');
  const [metaView, setMetaView] = useState<'json' | 'table'>('json');

  const runSearch = async () => {
    if (!query.trim()) {
      setResults([]);
      return;
    }
    try {
      const data = await searchMemory(query.trim(), limit);
      setResults(data);
    } catch {
      setStatusMsg('Search failed');
    }
  };

  const handleAdd = async () => {
    if (!newText.trim()) return;
    try {
      const res = await addMemory(newText.trim());
      setStatusMsg(`Added: ${res.id}`);
      setNewText('');
      await runSearch();
    } catch {
      setStatusMsg('Add failed');
    }
  };

  const handleCopy = async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setStatusMsg('ID kopiert');
    } catch {
      setStatusMsg('Kopieren fehlgeschlagen');
    }
  };

  useEffect(() => {
    const v = localStorage.getItem('memory_meta_view');
    if (v === 'json' || v === 'table') setMetaView(v);
  }, []);

  useEffect(() => {
    localStorage.setItem('memory_meta_view', metaView);
  }, [metaView]);

  const download = (content: string, type: string, filename: string) => {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const exportItemJSON = (item: MemoryItem) => {
    const payload = { id: item.id, distance: item.distance, metadata: item.metadata };
    download(JSON.stringify(payload, null, 2), 'application/json', `memory_${item.id}.json`);
  };

  const exportItemCSV = (item: MemoryItem) => {
    const rows = Object.entries(item.metadata || {}).map(([k, v]) => [k, typeof v === 'object' ? JSON.stringify(v) : String(v)]);
    const header = 'key,value';
    const body = rows.map(r => r.map(x => '"' + x.replaceAll('"', '""') + '"').join(',')).join('\n');
    const pre = `id,${item.id}\n` + `distance,${item.distance}\n`;
    download(`${header}\n${body}\n${pre}`, 'text/csv', `memory_${item.id}.csv`);
  };

  const exportAllJSON = () => {
    const payload = results.map(item => ({ id: item.id, distance: item.distance, metadata: item.metadata }));
    download(JSON.stringify(payload, null, 2), 'application/json', `memory_results.json`);
  };

  const exportAllCSV = () => {
    const header = 'id,key,value';
    const lines = results.flatMap(item => Object.entries(item.metadata || {}).map(([k, v]) => [item.id, k, typeof v === 'object' ? JSON.stringify(v) : String(v)]));
    const body = lines.map(r => r.map(x => '"' + x.replaceAll('"', '""') + '"').join(',')).join('\n');
    download(`${header}\n${body}`, 'text/csv', `memory_results.csv`);
  };

  useEffect(() => {
    // Auto-search on query changes with small debounce
    const t = setTimeout(runSearch, 300);
    return () => clearTimeout(t);
  }, [query, limit]);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Box component="div" sx={{ display: 'grid', gap: 2, gridTemplateColumns: '2fr 1fr' }}>
        <Box component="div">
          <GlassPanel sx={{ p: 2 }}>
            <Typography variant="overline" sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"', mb: 2, display: 'block' }}>
              MEMORY SEARCH
            </Typography>
            <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
              <TextField
                fullWidth
                size="small"
                label="Query"
                value={query}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setQuery(e.target.value)}
              />
              <TextField
                size="small"
                label="Limit"
                type="number"
                value={limit}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setLimit(Math.max(1, Math.min(50, Number(e.target.value))))}
                sx={{ width: 120 }}
              />
              <Button variant="contained" onClick={runSearch}>Search</Button>
              <ToggleButtonGroup
                value={metaView}
                exclusive
                onChange={(_, v) => v && setMetaView(v)}
                size="small"
                sx={{ ml: 'auto' }}
              >
                <ToggleButton value="json">JSON</ToggleButton>
                <ToggleButton value="table">Tabelle</ToggleButton>
              </ToggleButtonGroup>
              <Button variant="outlined" size="small" startIcon={<DownloadIcon />} onClick={exportAllJSON}>Export JSON (alle)</Button>
              <Button variant="outlined" size="small" startIcon={<DownloadIcon />} onClick={exportAllCSV}>Export CSV (alle)</Button>
            </Box>

            <List dense>
              {results.map((item) => (
                <Box key={item.id} sx={{ borderBottom: `1px solid ${SF_COLORS.border}` }}>
                  <ListItem sx={{ py: 1 }}>
                    <ListItemText
                      primary={item.document}
                      secondary={`distance=${item.distance.toFixed(3)} | source=${item.metadata?.source ?? 'unknown'}`}
                      primaryTypographyProps={{ sx: { color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' } }}
                      secondaryTypographyProps={{ sx: { color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' } }}
                    />
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Chip label={`d=${item.distance.toFixed(3)}`} size="small" sx={{ bgcolor: `${SF_COLORS.cyan}10`, color: SF_COLORS.cyan }} />
                      <Tooltip title="ID kopieren">
                        <IconButton size="small" onClick={() => handleCopy(item.id)}>
                          <ContentCopyIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </Box>
                  </ListItem>
                  <Accordion sx={{ bgcolor: 'transparent', boxShadow: 'none' }}>
                    <AccordionSummary expandIcon={<ExpandMoreIcon sx={{ color: SF_COLORS.cyan }} />}>
                      <Typography variant="caption" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>Details</Typography>
                    </AccordionSummary>
                    <AccordionDetails>
                      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                        <Box sx={{ display: 'flex', gap: 2 }}>
                          <Chip label={`id=${item.id}`} size="small" sx={{ bgcolor: `${SF_COLORS.blue}10`, color: SF_COLORS.blue }} />
                          <Chip label={`distance=${item.distance.toFixed(6)}`} size="small" sx={{ bgcolor: `${SF_COLORS.gold}10`, color: SF_COLORS.gold }} />
                        </Box>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <Typography variant="overline" sx={{ fontFamily: '"Share Tech Mono"', color: SF_COLORS.cyan }}>METADATA</Typography>
                          <Tooltip title="JSON kopieren">
                            <IconButton size="small" onClick={() => handleCopy(JSON.stringify(item.metadata ?? {}, null, 2))}>
                              <ContentCopyIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Export JSON">
                            <IconButton size="small" onClick={() => exportItemJSON(item)}>
                              <DownloadIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                          <Tooltip title="Export CSV">
                            <IconButton size="small" onClick={() => exportItemCSV(item)}>
                              <DownloadIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        </Box>
                        {metaView === 'json' ? (
                          <Box sx={{ bgcolor: `${SF_COLORS.border}30`, p: 1, borderRadius: 1, overflow: 'auto' }}>
                            <pre style={{ margin: 0, fontFamily: '"Share Tech Mono"', color: SF_COLORS.text }}>
                              {JSON.stringify(item.metadata ?? {}, null, 2)}
                            </pre>
                          </Box>
                        ) : (
                          <Table size="small" sx={{ bgcolor: 'transparent' }}>
                            <TableHead>
                              <TableRow>
                                <TableCell sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' }}>Key</TableCell>
                                <TableCell sx={{ color: SF_COLORS.cyan, fontFamily: '"Share Tech Mono"' }}>Value</TableCell>
                              </TableRow>
                            </TableHead>
                            <TableBody>
                              {Object.entries(item.metadata || {}).map(([k, v]) => (
                                <TableRow key={k}>
                                  <TableCell sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>{k}</TableCell>
                                  <TableCell sx={{ color: SF_COLORS.text, fontFamily: '"Share Tech Mono"' }}>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</TableCell>
                                </TableRow>
                              ))}
                              {Object.keys(item.metadata || {}).length === 0 && (
                                <TableRow>
                                  <TableCell colSpan={2} sx={{ color: SF_COLORS.text, opacity: 0.7, fontFamily: '"Share Tech Mono"' }}>keine Metadaten</TableCell>
                                </TableRow>
                              )}
                            </TableBody>
                          </Table>
                        )}
                      </Box>
                    </AccordionDetails>
                  </Accordion>
                </Box>
              ))}
              {results.length === 0 && (
                <Typography variant="caption" sx={{ color: SF_COLORS.text, opacity: 0.7 }}>
                  No results
                </Typography>
              )}
            </List>
          </GlassPanel>
        </Box>

        <Box component="div">
          <GlassPanel sx={{ p: 2 }}>
            <Typography variant="overline" sx={{ color: SF_COLORS.gold, fontFamily: '"Share Tech Mono"', mb: 2, display: 'block' }}>
              ADD MEMORY
            </Typography>
            <TextField
              multiline
              minRows={4}
              label="Text"
              value={newText}
              onChange={(e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setNewText(e.target.value)}
              fullWidth
              sx={{ mb: 2 }}
            />
            <Button variant="contained" onClick={handleAdd}>Add</Button>
            {statusMsg && (
              <Typography variant="caption" sx={{ display: 'block', mt: 1, color: SF_COLORS.cyan }}>
                {statusMsg}
              </Typography>
            )}
          </GlassPanel>
        </Box>
      </Box>
    </Box>
  );
};

export default MemoryExplorer;
