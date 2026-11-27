import React, { useState, useEffect, useRef } from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  LinearProgress,
  Alert,
  Chip,
  Paper,
  Grid,
  Divider,
} from '@mui/material';
import {
  CloudUpload as UploadIcon,
  InsertDriveFile as FileIcon,
  CheckCircle as SuccessIcon,
  Delete as DeleteIcon,
  ContentCopy as CopyIcon,
} from '@mui/icons-material';
import api from '../services/api';
import { Case } from '../types';

interface UploadResult {
  evidence_id: string;
  sha256_hash: string;
  file_size: number;
  status: string;
  filename: string;
}

const SUPPORTED_FORMATS = ['PDF', 'DOCX', 'TXT', 'CSV', 'JSON', 'JPG', 'PNG', 'PCAP', 'E01', 'DD'];
const MAX_FILE_SIZE = 100 * 1024 * 1024; // 100MB

const EvidenceUpload: React.FC = () => {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [cases, setCases] = useState<Case[]>([]);
  const [selectedCase, setSelectedCase] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [source, setSource] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [currentFileIndex, setCurrentFileIndex] = useState(0);
  const [results, setResults] = useState<UploadResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState(false);

  useEffect(() => {
    const fetchCases = async () => {
      try {
        const response = await api.get<Case[]>('/cases');
        setCases(response.data);
      } catch {
        // silent - will show empty dropdown
      }
    };
    fetchCases();
  }, []);

  const validateFile = (file: File): string | null => {
    if (file.size > MAX_FILE_SIZE) {
      return `${file.name} exceeds the 100MB file size limit`;
    }
    return null;
  };

  const handleFileSelect = (selectedFiles: FileList | null) => {
    if (!selectedFiles) return;
    const newFiles: File[] = [];
    const errors: string[] = [];

    Array.from(selectedFiles).forEach((file) => {
      const validationError = validateFile(file);
      if (validationError) {
        errors.push(validationError);
      } else {
        newFiles.push(file);
      }
    });

    if (errors.length > 0) {
      setError(errors.join('; '));
    }
    setFiles((prev) => [...prev, ...newFiles]);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    handleFileSelect(e.dataTransfer.files);
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(true);
  };

  const handleDragLeave = () => setDragActive(false);

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (!selectedCase) {
      setError('Please select a case');
      return;
    }
    if (files.length === 0) {
      setError('Please select at least one file');
      return;
    }

    setUploading(true);
    setError(null);
    setResults([]);

    for (let i = 0; i < files.length; i++) {
      setCurrentFileIndex(i);
      setUploadProgress(0);

      const formData = new FormData();
      formData.append('file', files[i]);
      formData.append('case_id', selectedCase);
      if (source.trim()) {
        formData.append('source', source.trim());
      }

      try {
        const response = await api.post<UploadResult>('/evidence/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (progressEvent) => {
            if (progressEvent.total) {
              setUploadProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
            }
          },
        });
        setResults((prev) => [...prev, { ...response.data, filename: files[i].name }]);
      } catch (err: any) {
        setResults((prev) => [
          ...prev,
          {
            evidence_id: '',
            sha256_hash: '',
            file_size: files[i].size,
            status: `Error: ${err.response?.data?.detail || 'Upload failed'}`,
            filename: files[i].name,
          },
        ]);
      }
    }

    setUploading(false);
    setUploadProgress(100);
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / 1048576).toFixed(1)} MB`;
  };

  return (
    <Box sx={{ p: 3, maxWidth: 900, mx: 'auto' }}>
      <Typography variant="h4" fontWeight={700} gutterBottom>
        Upload Evidence
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Upload forensic evidence files to a case. Files are encrypted, hashed, and recorded in the ledger.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Case Selection & Source */}
      <Card elevation={2} sx={{ borderRadius: 2, mb: 3 }}>
        <CardContent>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <FormControl fullWidth required>
                <InputLabel>Select Case</InputLabel>
                <Select
                  value={selectedCase}
                  label="Select Case"
                  onChange={(e) => setSelectedCase(e.target.value)}
                  disabled={uploading}
                >
                  {cases.map((c) => (
                    <MenuItem key={c.case_id} value={c.case_id}>
                      {c.case_id} — {c.case_name}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Source Information"
                placeholder="e.g., Suspect's laptop, Network capture, Crime scene photo"
                value={source}
                onChange={(e) => setSource(e.target.value)}
                disabled={uploading}
              />
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Drag & Drop Area */}
      <Card elevation={2} sx={{ borderRadius: 2, mb: 3 }}>
        <CardContent>
          <Paper
            variant="outlined"
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => fileInputRef.current?.click()}
            sx={{
              p: 4,
              textAlign: 'center',
              cursor: 'pointer',
              borderStyle: 'dashed',
              borderWidth: 2,
              borderColor: dragActive ? 'primary.main' : 'grey.300',
              bgcolor: dragActive ? 'primary.50' : 'grey.50',
              transition: 'all 0.2s',
              '&:hover': {
                borderColor: 'primary.main',
                bgcolor: 'primary.50',
              },
            }}
          >
            <UploadIcon sx={{ fontSize: 48, color: dragActive ? 'primary.main' : 'grey.500', mb: 1 }} />
            <Typography variant="h6" fontWeight={600} color={dragActive ? 'primary.main' : 'text.primary'}>
              {dragActive ? 'Drop files here' : 'Drag & drop files here'}
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              or click to browse
            </Typography>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              hidden
              onChange={(e) => handleFileSelect(e.target.files)}
            />
          </Paper>

          {/* Supported formats */}
          <Box sx={{ mt: 2, display: 'flex', gap: 0.5, flexWrap: 'wrap', alignItems: 'center' }}>
            <Typography variant="caption" color="text.secondary" sx={{ mr: 0.5 }}>
              Supported:
            </Typography>
            {SUPPORTED_FORMATS.map((fmt) => (
              <Chip key={fmt} label={`.${fmt.toLowerCase()}`} size="small" variant="outlined" sx={{ fontSize: 11 }} />
            ))}
            <Typography variant="caption" color="text.secondary" sx={{ ml: 1 }}>
              (Max 100MB per file)
            </Typography>
          </Box>

          {/* File List */}
          {files.length > 0 && (
            <Box sx={{ mt: 2 }}>
              <Divider sx={{ mb: 2 }} />
              <Typography variant="subtitle2" fontWeight={600} gutterBottom>
                Selected Files ({files.length})
              </Typography>
              {files.map((file, index) => (
                <Box
                  key={index}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 1,
                    py: 1,
                    px: 1,
                    borderRadius: 1,
                    '&:hover': { bgcolor: 'grey.50' },
                  }}
                >
                  <FileIcon color="action" />
                  <Typography variant="body2" sx={{ flexGrow: 1 }}>
                    {file.name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {formatFileSize(file.size)}
                  </Typography>
                  <Button
                    size="small"
                    color="error"
                    onClick={() => removeFile(index)}
                    disabled={uploading}
                    sx={{ minWidth: 'auto' }}
                  >
                    <DeleteIcon fontSize="small" />
                  </Button>
                </Box>
              ))}
            </Box>
          )}
        </CardContent>
      </Card>

      {/* Upload Progress */}
      {uploading && (
        <Card elevation={2} sx={{ borderRadius: 2, mb: 3 }}>
          <CardContent>
            <Typography variant="subtitle2" fontWeight={600} gutterBottom>
              Uploading file {currentFileIndex + 1} of {files.length}: {files[currentFileIndex]?.name}
            </Typography>
            <LinearProgress variant="determinate" value={uploadProgress} sx={{ height: 8, borderRadius: 4, mt: 1 }} />
            <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, display: 'block' }}>
              {uploadProgress}% complete
            </Typography>
          </CardContent>
        </Card>
      )}

      {/* Upload Button */}
      <Box sx={{ mb: 3 }}>
        <Button
          variant="contained"
          size="large"
          startIcon={<UploadIcon />}
          onClick={handleUpload}
          disabled={uploading || files.length === 0}
          sx={{
            borderRadius: 2,
            textTransform: 'none',
            fontWeight: 600,
            px: 4,
          }}
        >
          {uploading ? `Uploading... (${currentFileIndex + 1}/${files.length})` : `Upload ${files.length} File${files.length !== 1 ? 's' : ''}`}
        </Button>
      </Box>

      {/* Upload Results */}
      {results.length > 0 && (
        <Card elevation={2} sx={{ borderRadius: 2 }}>
          <CardContent>
            <Typography variant="h6" fontWeight={600} gutterBottom>
              Upload Results
            </Typography>
            {results.map((result, index) => (
              <Paper
                key={index}
                variant="outlined"
                sx={{
                  p: 2,
                  mb: 1,
                  borderRadius: 2,
                  borderColor: result.evidence_id ? 'success.main' : 'error.main',
                  borderLeftWidth: 4,
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 1 }}>
                  {result.evidence_id ? (
                    <SuccessIcon color="success" />
                  ) : (
                    <Typography color="error">✗</Typography>
                  )}
                  <Typography fontWeight={600}>{result.filename}</Typography>
                </Box>
                {result.evidence_id ? (
                  <Grid container spacing={2}>
                    <Grid item xs={12} sm={6}>
                      <Typography variant="caption" color="text.secondary">Evidence ID</Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <Typography variant="body2" fontFamily="monospace">{result.evidence_id}</Typography>
                        <Button size="small" sx={{ minWidth: 'auto', p: 0.5 }} onClick={() => copyToClipboard(result.evidence_id)}>
                          <CopyIcon sx={{ fontSize: 14 }} />
                        </Button>
                      </Box>
                    </Grid>
                    <Grid item xs={12} sm={6}>
                      <Typography variant="caption" color="text.secondary">SHA-256 Hash</Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <Typography variant="body2" fontFamily="monospace" sx={{ wordBreak: 'break-all', fontSize: 11 }}>
                          {result.sha256_hash}
                        </Typography>
                        <Button size="small" sx={{ minWidth: 'auto', p: 0.5 }} onClick={() => copyToClipboard(result.sha256_hash)}>
                          <CopyIcon sx={{ fontSize: 14 }} />
                        </Button>
                      </Box>
                    </Grid>
                    <Grid item xs={6} sm={3}>
                      <Typography variant="caption" color="text.secondary">File Size</Typography>
                      <Typography variant="body2">{formatFileSize(result.file_size)}</Typography>
                    </Grid>
                    <Grid item xs={6} sm={3}>
                      <Typography variant="caption" color="text.secondary">Status</Typography>
                      <Chip label={result.status} size="small" color="success" />
                    </Grid>
                  </Grid>
                ) : (
                  <Typography variant="body2" color="error">
                    {result.status}
                  </Typography>
                )}
              </Paper>
            ))}
          </CardContent>
        </Card>
      )}
    </Box>
  );
};

export default EvidenceUpload;
