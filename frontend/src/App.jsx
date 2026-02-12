import { useState, useCallback, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import FileDetail from './components/FileDetail';

const API = '/api';

export default function App() {
    const [files, setFiles] = useState([]);
    const [selectedFileId, setSelectedFileId] = useState(null);
    const [fileDetail, setFileDetail] = useState(null);
    const [loading, setLoading] = useState(false);
    const [detailLoading, setDetailLoading] = useState(false);
    const [error, setError] = useState(null);
    const [analysisStatus, setAnalysisStatus] = useState(null);
    const [progressMsg, setProgressMsg] = useState('');

    // ── Analyse a repo / folder ──────────────────────────────────────────
    const handleAnalyze = useCallback(async (source, useLLM, llmProvider) => {
        setLoading(true);
        setError(null);
        setFiles([]);
        setFileDetail(null);
        setSelectedFileId(null);
        setAnalysisStatus(null);
        setProgressMsg('Connecting to source…');

        try {
            setProgressMsg(
                source.includes('github.com')
                    ? 'Fetching repository from GitHub API (this may take a minute)…'
                    : 'Scanning local directory…'
            );

            const res = await fetch(`${API}/analyze`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source,
                    use_llm: useLLM,
                    llm_provider: llmProvider || null,
                }),
            });

            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.detail || `Server returned HTTP ${res.status}`);
            }

            const { analysis_id } = await res.json();
            setProgressMsg('Analysis complete — loading files…');

            // Fetch files
            const filesRes = await fetch(`${API}/files?analysis_id=${analysis_id}`);
            if (!filesRes.ok) throw new Error('Failed to fetch file list');
            const filesData = await filesRes.json();

            if (filesData.length === 0) {
                setAnalysisStatus({
                    type: 'warning',
                    message: `Analysis #${analysis_id} complete — but no supported files found. Supported: .py, .js, .jsx, .ts, .tsx`,
                });
            } else {
                setAnalysisStatus({
                    type: 'success',
                    message: `Analysis #${analysis_id} complete — ${filesData.length} file(s) found`,
                });
            }

            setFiles(filesData);
            setProgressMsg('');

            // Auto-select the first file
            if (filesData.length > 0) {
                loadFileDetail(filesData[0].id);
            }
        } catch (err) {
            console.error('Analysis error:', err);
            setError(err.message);
            setAnalysisStatus({ type: 'error', message: err.message });
            setProgressMsg('');
        } finally {
            setLoading(false);
        }
    }, []);

    // ── Load file detail ────────────────────────────────────────────────
    const loadFileDetail = useCallback(async (fileId) => {
        setSelectedFileId(fileId);
        setDetailLoading(true);
        setError(null);

        try {
            const res = await fetch(`${API}/files/${fileId}`);
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.detail || 'Failed to load file details');
            }
            const data = await res.json();
            setFileDetail(data);
        } catch (err) {
            console.error('File detail error:', err);
            setFileDetail(null);
            setError(err.message);
        } finally {
            setDetailLoading(false);
        }
    }, []);

    return (
        <div className="app-layout">
            <Sidebar
                files={files}
                selectedFileId={selectedFileId}
                onSelectFile={loadFileDetail}
                onAnalyze={handleAnalyze}
                loading={loading}
                analysisStatus={analysisStatus}
                progressMsg={progressMsg}
            />
            <main className="main-content">
                {detailLoading ? (
                    <div className="loading-spinner">
                        <div className="spinner" />
                        Loading file details…
                    </div>
                ) : fileDetail ? (
                    <FileDetail file={fileDetail} />
                ) : loading ? (
                    <div className="empty-state">
                        <div className="spinner" style={{ width: 32, height: 32 }} />
                        <h2>Analysing…</h2>
                        <p>{progressMsg || 'Processing source code…'}</p>
                    </div>
                ) : (
                    <div className="empty-state">
                        <div className="logo">🔍</div>
                        <h2>Code Intelligence System</h2>
                        <p>
                            Enter a <strong>GitHub repository URL</strong> or a <strong>local folder path</strong> in
                            the sidebar, then click <strong>Analyse</strong> to explore the codebase structure.
                        </p>
                        <div className="examples-box">
                            <strong>Examples:</strong>
                            <code>https://github.com/pallets/flask</code>
                            <code>C:\Users\YourName\projects\my-app</code>
                        </div>
                    </div>
                )}
                {error && !loading && (
                    <div className="error-msg">
                        ⚠️ <strong>Error:</strong> {error}
                    </div>
                )}
            </main>
        </div>
    );
}
