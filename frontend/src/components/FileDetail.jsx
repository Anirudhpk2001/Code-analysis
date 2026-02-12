export default function FileDetail({ file }) {
    if (!file) return null;

    const stats = [
        { label: 'Imports', count: file.imports?.length || 0, color: 'var(--tag-import)' },
        { label: 'Functions', count: file.functions?.length || 0, color: 'var(--tag-fn)' },
        { label: 'Classes', count: file.classes?.length || 0, color: 'var(--tag-class)' },
        { label: 'Instances', count: file.instances?.length || 0, color: 'var(--tag-instance)' },
        { label: 'Calls', count: file.function_calls?.length || 0, color: 'var(--tag-call)' },
    ];

    return (
        <div className="file-detail">
            {/* Header */}
            <div className="file-detail-header">
                <h2>{file.file_name}</h2>
                <div className="filepath">{file.file_path}</div>
                {file.language && <span className="lang-badge">{file.language}</span>}
                {file.architectural_role && (
                    <span className="role-badge">{file.architectural_role}</span>
                )}
            </div>

            {/* Stats bar */}
            <div className="stats-bar">
                {stats.map((s) => (
                    <div className="stat-chip" key={s.label}>
                        <span className="stat-dot" style={{ background: s.color }} />
                        <span className="stat-label">{s.label}</span>
                        <span className="stat-count">{s.count}</span>
                    </div>
                ))}
            </div>

            {/* Summary */}
            {file.summary && (
                <div className="summary-card">
                    <strong>Summary</strong>
                    {file.summary}
                </div>
            )}

            {/* Imports */}
            {file.imports?.length > 0 && (
                <Section title="Imports" count={file.imports.length} tagClass="tag-import">
                    {file.imports.map((imp) => (
                        <div className="meta-card" key={imp.id}>
                            <div className="card-header">
                                <span className="card-name">{imp.module_name}</span>
                                <span className="line-badge">L{imp.line_number}</span>
                            </div>
                            {imp.alias && <div className="card-detail">as {imp.alias}</div>}
                        </div>
                    ))}
                </Section>
            )}

            {/* Functions */}
            {file.functions?.length > 0 && (
                <Section title="Functions" count={file.functions.length} tagClass="tag-function">
                    {file.functions.map((fn) => (
                        <div className="meta-card" key={fn.id}>
                            <div className="card-header">
                                <span className="card-name">
                                    {fn.is_method ? '⬥ ' : 'ƒ '}
                                    {fn.name}({fn.arguments?.join(', ') || ''})
                                </span>
                                <span className="line-badge">L{fn.line_number}</span>
                            </div>
                            {fn.description && (
                                <div className="card-description">{fn.description}</div>
                            )}
                        </div>
                    ))}
                </Section>
            )}

            {/* Classes */}
            {file.classes?.length > 0 && (
                <Section title="Classes" count={file.classes.length} tagClass="tag-class">
                    {file.classes.map((cls) => (
                        <div className="meta-card" key={cls.id}>
                            <div className="card-header">
                                <span className="card-name">◆ {cls.name}</span>
                                <span className="line-badge">L{cls.line_number}</span>
                            </div>
                            {cls.methods?.length > 0 && (
                                <div className="card-detail">
                                    Methods: {cls.methods.join(', ')}
                                </div>
                            )}
                        </div>
                    ))}
                </Section>
            )}

            {/* Instances */}
            {file.instances?.length > 0 && (
                <Section title="Instances" count={file.instances.length} tagClass="tag-instance">
                    {file.instances.map((inst) => (
                        <div className="meta-card" key={inst.id}>
                            <div className="card-header">
                                <span className="card-name">
                                    {inst.variable_name} = {inst.class_name}(…)
                                </span>
                                <span className="line-badge">L{inst.line_number}</span>
                            </div>
                        </div>
                    ))}
                </Section>
            )}

            {/* Function Calls */}
            {file.function_calls?.length > 0 && (
                <Section title="Function Calls" count={file.function_calls.length} tagClass="tag-call">
                    {file.function_calls.map((call) => (
                        <div className="meta-card" key={call.id}>
                            <div className="card-header">
                                <span className="card-name">{call.function_name}()</span>
                                <span className="line-badge">L{call.line_number}</span>
                            </div>
                        </div>
                    ))}
                </Section>
            )}

            {/* Empty state */}
            {stats.every((s) => s.count === 0) && !file.summary && (
                <div className="empty-file-msg">
                    This file has no parseable content (it may be empty or use unsupported syntax).
                </div>
            )}
        </div>
    );
}

function Section({ title, count, tagClass, children }) {
    return (
        <div className="section">
            <div className="section-title">
                <span className={`tag ${tagClass}`}>{title}</span>
                <span className="count">{count}</span>
            </div>
            <div className="item-grid">{children}</div>
        </div>
    );
}
