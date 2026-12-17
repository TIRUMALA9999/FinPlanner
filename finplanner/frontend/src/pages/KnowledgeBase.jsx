import { useEffect, useRef, useState } from "react";
import { FiRefreshCw, FiTrash2, FiUpload } from "react-icons/fi";
import { deleteDocument, listDocuments, uploadDocument } from "../services/chatService";
export default function KnowledgeBase() {
const [documents, setDocuments] = useState([]);
const [loading, setLoading] = useState(true);
const [error, setError] = useState("");
const [ingestFile, setIngestFile] = useState(null);
const [uploading, setUploading] = useState(false);
const [uploadStatus, setUploadStatus] = useState("");
const [search, setSearch] = useState("");
const [toast, setToast] = useState("");
const ingestInputRef = useRef(null);
async function loadDocuments() {
  setLoading(true); setError("");
  try { setDocuments((await listDocuments()).documents || []); }
  catch (e) { setError(e.message); } finally { setLoading(false); }
}
// eslint-disable-next-line react-hooks/set-state-in-effect -- data fetch on mount
useEffect(() => { void loadDocuments(); }, []);
useEffect(() => {
  if (!toast) return;
  const t = setTimeout(() => setToast(""), 3000);
  return () => clearTimeout(t);
}, [toast]);
async function handleIngest() {
  if (!ingestFile || uploading) return;
  setUploading(true); setUploadStatus(`Uploading ${ingestFile.name}...`);
  try {
    const r = await uploadDocument(ingestFile);
    setUploadStatus(r.chunks_indexed > 0
      ? `✅ ${r.filename} ingested — ${r.chunks_indexed} chunks stored in OpenSearch.`
      : `📄 ${r.filename} already in corpus.`);
    setIngestFile(null);
    if (ingestInputRef.current) ingestInputRef.current.value = "";
    await loadDocuments(); setToast("✅ Document ingested");
  } catch (e) { setUploadStatus(`❌ ${e.message}`); }
  finally { setUploading(false); }
}
async function handleDelete(filename) {
  if (!window.confirm(`Delete ${filename} from the knowledge base?`)) return;
  try { await deleteDocument(filename); await loadDocuments(); setToast("🗑️ Document deleted"); }
  catch (e) { alert(e.message); }
}
const totalChunks = documents.reduce((s, d) => s + d.chunks, 0);
const visible = documents.filter((d) => [d.filename, d.uploaded_by].join(" ").toLowerCase().includes(search.toLowerCase()));
return (
  <div className="kb-page">
    <div className="page-header">
      <div><h1>Knowledge Base</h1><p className="page-subtitle">Documents in OpenSearch for the AI chatbot</p></div>
      <button className="btn-ghost" onClick={loadDocuments} disabled={loading}><FiRefreshCw /> Refresh</button>
    </div>
    <div className="stat-row">
      <div className="stat-card"><div className="stat-value">{documents.length}</div><div className="stat-label">Documents</div></div>
      <div className="stat-card"><div className="stat-value">{totalChunks}</div><div className="stat-label">Chunks in OpenSearch</div></div>
      <div className="stat-card"><div className="stat-value">{documents.length ? Math.round(totalChunks / documents.length) : 0}</div><div className="stat-label">Avg chunks / document</div></div>
    </div>
    <div className="ingestion-section">
      <div className="ingestion-head">
        <h3><FiUpload /> Document Ingestion Pipeline</h3>
        <p>Chunked, embedded, and stored in OpenSearch. Max 10 MB.</p>
      </div>
      <div className="upload-row">
        <label className={`dropzone ${ingestFile ? "has-file" : ""}`}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => { e.preventDefault(); setIngestFile(e.dataTransfer.files[0] || null); }}>
          <FiUpload className="dropzone-icon" />
          <span className="dropzone-text">
            {ingestFile ? <strong>{ingestFile.name}</strong> : <><strong>Choose a file</strong> or drag &amp; drop it here</>}
            <small>PDF, DOCX, CSV, XLSX, PPTX, images, audio, video and more</small>
          </span>
          <input type="file" ref={ingestInputRef} hidden onChange={(e) => setIngestFile(e.target.files[0] || null)}
            accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm" />
        </label>
        <button className="btn-primary upload-btn" onClick={handleIngest} disabled={!ingestFile || uploading}>
          <FiUpload /> {uploading ? "Ingesting..." : "Upload & Ingest"}
        </button>
      </div>
      {uploadStatus && <p className="upload-status">{uploadStatus}</p>}
    </div>
    <div className="table-card kb-table-card">
      <div className="table-toolbar">
        <input className="table-search" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="🔍 Search documents..." />
        <span className="page-subtitle">{visible.length} shown</span>
      </div>
      {loading ? <div className="skeleton"><div /><div /><div /><div /></div>
      : error ? <div className="empty-state"><p className="empty-title">Could not load documents</p><p className="kb-error">❌ {error}</p></div>
      : !visible.length ? <div className="empty-state"><p className="empty-title">No documents found</p><p>Upload a document above to build your knowledge base.</p></div>
      : (
        <div className="table-wrap"><table className="data-table">
          <thead><tr><th>Document</th><th className="num">Chunks</th><th>Uploaded by</th><th>Latest upload</th><th className="actions">Actions</th></tr></thead>
          <tbody>{visible.map((doc) => (
            <tr key={doc.filename}>
              <td><strong>{doc.filename}</strong></td>
              <td className="num"><span className="tag">{doc.chunks}</span></td>
              <td>{doc.uploaded_by || "-"}</td>
              <td>{doc.latest_upload ? new Date(doc.latest_upload).toLocaleString() : "-"}</td>
              <td className="actions"><button className="icon-btn danger" onClick={() => handleDelete(doc.filename)}><FiTrash2 /></button></td>
            </tr>))}
          </tbody>
        </table></div>
      )}
    </div>
    {toast && <div className="toast">{toast}</div>}
  </div>
);
}