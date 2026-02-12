import { useState } from 'react';
import FolderPicker from './FolderPicker';

export default function Sidebar({
    files,
    selectedFileId,
    onSelectFile,
    onAnalyze,
    loading,
    analysisStatus,
    progressMsg,
}) {
    const [source, setSource] = useState('');
    const [useLLM, setUseLLM] = useState(false);
    const [llmProvider, setLlmProvider] = useState('gemini');
    const [inputMode, setInputMode] = useState('github'); // "github" | "local"
    const [showFolderPicker, setShowFolderPicker] = useState(false);

    const handleSubmit = (e) => {
        e.preventDefault();
        if (!source.trim()) return;
        onAnalyze(source.trim(), useLLM, llmProvider);
    };

    const handleFolderSelect = (folderPath) => {
        setSource(folderPath);
        // Auto-trigger analysis after selecting a folder
        onAnalyze(folderPath, useLLM, llmProvider);
    };

    const langIcon = (lang) => {
        switch (lang) {
            case 'python': return '🐍';
            case 'javascript': return '🟨';
            case 'typescript': return '🔷';
            default: return '📄';
        }
    };

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <h1>⚡ CodeIntel</h1>

                {/* Source mode tabs */}
                <div className="source-tabs">
                    <button
                        className={`source-tab ${inputMode === 'github' ? 'active' : ''}`}
                        onClick={() => { setInputMode('github'); setSource(''); }}
                    >
                        🌐 GitHub URL
                    </button>
                    <button
                        className={`source-tab ${inputMode === 'local' ? 'active' : ''}`}
                        onClick={() => {
                            setInputMode('local');
                            setSource('');
                            setShowFolderPicker(true);
                        }}
                    >
                        📁 Local Folder
                    </button>
                </div>

                <form className="input-group" onSubmit={handleSubmit}>
                    {inputMode === 'github' ? (
                        <input
                            type="text"
                            placeholder="https://github.com/owner/repo"
                            value={source}
                            onChange={(e) => setSource(e.target.value)}
                        />
                    ) : (
                        <div className="local-folder-input">
                            <div
                                className="folder-display"
                                onClick={() => setShowFolderPicker(true)}
                            >
                                <span className="folder-display-icon">📂</span>
                                <span className="folder-display-text">
                                    {source || 'Click to browse for a folder…'}
                                </span>
                            </div>
                            <button
                                type="button"
                                className="btn-browse"
                                onClick={() => setShowFolderPicker(true)}
                            >
                                Browse…
                            </button>
                        </div>
                    )}

                    <div className="input-hint">
                        {inputMode === 'github'
                            ? 'Paste a public GitHub repo URL (uses GitHub API, no cloning)'
                            : 'Browse and select a folder on this machine'}
                    </div>

                    <div className="llm-toggle">
                        <label>
                            <input
                                type="checkbox"
                                checked={useLLM}
                                onChange={(e) => setUseLLM(e.target.checked)}
                            />
                            LLM Enrichment
                        </label>
                        {useLLM && (
                            <select value={llmProvider} onChange={(e) => setLlmProvider(e.target.value)}>
                                <option value="gemini">Gemini</option>
                                <option value="ollama">Ollama</option>
                                <option value="openai">OpenAI</option>
                            </select>
                        )}
                    </div>

                    <button className="btn-analyze" type="submit" disabled={loading || !source.trim()}>
                        {loading ? '⏳ Analysing…' : '🚀 Analyse'}
                    </button>
                </form>

                {/* Progress message */}
                {loading && progressMsg && (
                    <div className="status-msg info">
                        <div className="spinner" style={{ width: 12, height: 12, borderWidth: 2 }} />
                        {progressMsg}
                    </div>
                )}

                {/* Result status */}
                {!loading && analysisStatus && (
                    <div className={`status-msg ${analysisStatus.type}`}>
                        {analysisStatus.type === 'success' && '✅ '}
                        {analysisStatus.type === 'warning' && '⚠️ '}
                        {analysisStatus.type === 'error' && '❌ '}
                        {analysisStatus.message}
                    </div>
                )}
            </div>

            <div className="file-list">
                {files.length === 0 && !loading && (
                    <div className="file-list-empty">
                        No files yet — run an analysis above.
                    </div>
                )}
                {files.map((f) => (
                    <div
                        key={f.id}
                        className={`file-item ${f.id === selectedFileId ? 'active' : ''}`}
                        onClick={() => onSelectFile(f.id)}
                    >
                        <span className="file-icon">{langIcon(f.language)}</span>
                        <div className="file-info">
                            <div className="file-name">{f.file_name}</div>
                            <div className="file-path">{f.file_path}</div>
                        </div>
                    </div>
                ))}
            </div>

            <div className="sidebar-footer">
                {files.length > 0 ? `${files.length} file(s) analysed` : 'Code Intelligence System v1.0'}
            </div>

            {/* Folder Picker Modal */}
            <FolderPicker
                isOpen={showFolderPicker}
                onClose={() => setShowFolderPicker(false)}
                onSelect={handleFolderSelect}
            />
        </aside>
    );
}
