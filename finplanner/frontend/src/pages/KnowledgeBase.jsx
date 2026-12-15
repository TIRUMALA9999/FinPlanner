import { useEffect, useRef, useState } from "react";
import { deleteDocument, listDocuments, uploadDocument } from "../services/chatService";

export default function KnowledgeBase() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [ingestFile, setIngestFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const ingestInputRef = useRef(null);

  async function loadDocuments() {
    setLoading(true);
    setError("");
    try {
      const result = await listDocuments();
      setDocuments(result.documents || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadDocuments(); }, []);

  async function handleIngest() {
    if (!ingestFile || uploading) return;
    setUploading(true);
    setUploadStatus(`Uploading ${ingestFile.name}...`);
    try {
      const result = await uploadDocument(ingestFile);
      setUploadStatus(
        result.chunks_indexed > 0
          ? `✅ ${result.filename} ingested — ${result.chunks_indexed} chunks stored in OpenSearch.`
          : `📄 ${result.filename} already in the corpus — nothing new to index.`
      );
      setIngestFile(null);
      if (ingestInputRef.current) ingestInputRef.current.value = "";
      await loadDocuments();
    } catch (e) {
      setUploadStatus(`❌ ${e.message}`);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(filename) {
    if (!window.confirm(`Delete ${filename} from the knowledge base?`)) return;
    try {
      await deleteDocument(filename);
      await loadDocuments();
    } catch (e) {
      alert(e.message);
    }
  }

  const totalChunks = documents.reduce((sum, d) => sum + d.chunks, 0);

  return (
    <div className="kb-page">
      <div className="kb-header">
        <h2>Knowledge Base</h2>
        <button onClick={loadDocuments} disabled={loading}>Refresh</button>
      </div>
      <p className="kb-summary">
        {documents.length} documents · {totalChunks} chunks in OpenSearch
      </p>

      <div className="ingestion-section">
        <h3>Document Ingestion Pipeline</h3>
        <p>Upload a document — it will be chunked, embedded, and stored in OpenSearch.</p>
        <input
          type="file"
          ref={ingestInputRef}
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm"
          onChange={(e) => setIngestFile(e.target.files[0] || null)}
        />
        <button onClick={handleIngest} disabled={!ingestFile || uploading}>
          {uploading ? "Ingesting..." : "Upload & Ingest"}
        </button>
        {uploadStatus && <p>{uploadStatus}</p>}
      </div>

      {loading && <p>Loading documents...</p>}
      {error && <p className="kb-error">❌ {error}</p>}
      {!loading && !error && documents.length === 0 && (
        <p>No documents ingested yet.</p>
      )}
      {documents.length > 0 && (
        <table className="kb-table">
          <thead>
            <tr><th>Document</th><th>Chunks</th><th>Uploaded by</th><th>Latest upload</th><th></th></tr>
          </thead>
          <tbody>
            {documents.map((doc) => (
              <tr key={doc.filename}>
                <td>{doc.filename}</td>
                <td>{doc.chunks}</td>
                <td>{doc.uploaded_by || "-"}</td>
                <td>{doc.latest_upload ? new Date(doc.latest_upload).toLocaleString() : "-"}</td>
                <td><button className="kb-delete" onClick={() => handleDelete(doc.filename)}>Delete</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}