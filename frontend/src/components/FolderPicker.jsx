import { useState, useEffect, useCallback } from 'react';

const API = '/api';

export default function FolderPicker({ isOpen, onClose, onSelect }) {
    const [currentPath, setCurrentPath] = useState('');
    const [parentPath, setParentPath] = useState(null);
    const [folders, setFolders] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    const loadFolder = useCallback(async (path) => {
        setLoading(true);
        setError(null);
        try {
            const url = path
                ? `${API}/browse?path=${encodeURIComponent(path)}`
                : `${API}/browse`;
            const res = await fetch(url);
            if (!res.ok) {
                const data = await res.json().catch(() => ({}));
                throw new Error(data.detail || `HTTP ${res.status}`);
            }
            const data = await res.json();
            setCurrentPath(data.current);
            setParentPath(data.parent);
            setFolders(data.folders);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        if (isOpen) {
            loadFolder(null);
        }
    }, [isOpen, loadFolder]);

    if (!isOpen) return null;

    const handleSelect = () => {
        onSelect(currentPath);
        onClose();
    };

    const pathParts = currentPath.split(/[/\\]/).filter(Boolean);

    return (
        <div className="folder-picker-overlay" onClick={onClose}>
            <div className="folder-picker-modal" onClick={(e) => e.stopPropagation()}>
                {/* Header */}
                <div className="fp-header">
                    <h3>📁 Select a Folder</h3>
                    <button className="fp-close" onClick={onClose}>✕</button>
                </div>

                {/* Breadcrumb path */}
                <div className="fp-breadcrumb">
                    {pathParts.map((part, i) => (
                        <span key={i}>
                            <button
                                className="fp-breadcrumb-item"
                                onClick={() => {
                                    // Reconstruct path up to this part
                                    const isWindows = currentPath.includes('\\') || /^[A-Z]:/.test(currentPath);
                                    const sep = isWindows ? '\\' : '/';
                                    let reconstructed;
                                    if (isWindows) {
                                        reconstructed = pathParts.slice(0, i + 1).join(sep);
                                    } else {
                                        reconstructed = sep + pathParts.slice(0, i + 1).join(sep);
                                    }
                                    loadFolder(reconstructed);
                                }}
                            >
                                {part}
                            </button>
                            {i < pathParts.length - 1 && <span className="fp-sep">›</span>}
                        </span>
                    ))}
                </div>

                {/* Error */}
                {error && (
                    <div className="fp-error">⚠️ {error}</div>
                )}

                {/* Folder list */}
                <div className="fp-folder-list">
                    {loading ? (
                        <div className="fp-loading">
                            <div className="spinner" style={{ width: 18, height: 18, borderWidth: 2 }} />
                            Loading…
                        </div>
                    ) : folders.length === 0 ? (
                        <div className="fp-empty">No subdirectories found</div>
                    ) : (
                        folders.map((folder) => (
                            <div
                                key={folder.path}
                                className="fp-folder-item"
                                onClick={() => loadFolder(folder.path)}
                            >
                                <span className="fp-folder-icon">📂</span>
                                <span className="fp-folder-name">{folder.name}</span>
                                <span className="fp-chevron">›</span>
                            </div>
                        ))
                    )}
                </div>

                {/* Footer actions */}
                <div className="fp-footer">
                    {parentPath && (
                        <button className="fp-btn fp-btn-back" onClick={() => loadFolder(parentPath)}>
                            ⬆ Go Up
                        </button>
                    )}
                    <div className="fp-spacer" />
                    <button className="fp-btn fp-btn-cancel" onClick={onClose}>
                        Cancel
                    </button>
                    <button className="fp-btn fp-btn-select" onClick={handleSelect} disabled={!currentPath}>
                        ✓ Select This Folder
                    </button>
                </div>
            </div>
        </div>
    );
}
