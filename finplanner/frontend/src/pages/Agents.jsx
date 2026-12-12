import { useRef, useState } from "react";
import { FiMic, FiPaperclip } from "react-icons/fi";
import { askDocument, streamChat, uploadDocument } from "../services/chatService";

export default function Agents() {
  // Ingestion pipeline state
  const [ingestFile, setIngestFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const ingestInputRef = useRef(null);

  // Chat state
  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [chatFile, setChatFile] = useState(null);
  const [listening, setListening] = useState(false);
  const chatFileInputRef = useRef(null);
  const recognitionRef = useRef(null);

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
    } catch {
      setUploadStatus("❌ Upload failed. Check the backend is running.");
    } finally {
      setUploading(false);
    }
  }

  function handleMic() {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      alert("Voice input is not supported in this browser. Use Chrome.");
      return;
    }

    if (listening) {
      recognitionRef.current?.stop();
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map((result) => result[0].transcript)
        .join("");
      setPrompt(transcript);
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);

    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
  }

  async function handleSend() {
    if (!prompt.trim() || loading) return;

    const question = prompt;
    const attachedFile = chatFile;
    const userText = attachedFile
      ? `📄 ${attachedFile.name} — ${question}`
      : question;

    setMessages((prev) => [...prev, { role: "user", text: userText }]);
    setPrompt("");
    setChatFile(null);
    setLoading(true);
    setWaiting(true);

    let firstChunk = true;
    const onChunk = (data) => {
      if (firstChunk) {
        firstChunk = false;
        setWaiting(false);
      }
      if (data.error) {
        setMessages((prev) => [
          ...prev,
          { role: "agent", text: `Error: ${data.error}` },
        ]);
      } else if (data.response) {
        setMessages((prev) => {
          const last = prev[prev.length - 1];
          if (last && last.role === "agent" && last.streaming) {
            const updated = [...prev];
            updated[updated.length - 1] = {
              ...last,
              text: last.text + data.response,
            };
            return updated;
          }
          return [...prev, { role: "agent", text: data.response, streaming: true }];
        });
      }
    };

    try {
      if (attachedFile) {
        // Direct document answer — no chunking, nothing stored
        await askDocument(attachedFile, question, onChunk);
      } else {
        // Corpus RAG search over ingested documents
        await streamChat(question, onChunk);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "agent", text: "Error: Ollama is not available" },
      ]);
    } finally {
      setLoading(false);
      setWaiting(false);
    }
  }

  function handleClear() {
    setMessages([]);
  }

  return (
    <div className="agents-page">
      <div className="agents-header">
        <h2>Agents</h2>
        <button onClick={handleClear} disabled={messages.length === 0}>
          Clear
        </button>
      </div>

      {/* Ingestion pipeline: chunk + embed + store, no answering */}
      <div className="ingestion-section">
        <h3>Document Ingestion Pipeline</h3>
        <p>Upload a document — it will be chunked, embedded, and stored in OpenSearch.</p>
        <input
          type="file"
          ref={ingestInputRef}
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html"
          onChange={(e) => setIngestFile(e.target.files[0] || null)}
        />
        <button onClick={handleIngest} disabled={!ingestFile || uploading}>
          {uploading ? "Ingesting..." : "Upload & Ingest"}
        </button>
        {uploadStatus && <p>{uploadStatus}</p>}
      </div>

      {/* Chat: attach = direct answer, no attach = corpus RAG */}
      <div className="chat-section">
        <h3>Chat</h3>
        <div className="chat-messages">
          {messages.map((message, index) => (
            <p
              key={index}
              className={message.role === "user" ? "chat-user" : "chat-agent"}
            >
              {message.text}
            </p>
          ))}
          {waiting && <p className="chat-agent">Thinking...</p>}
        </div>

        {chatFile && (
          <div className="file-chip">
            <span>📄 {chatFile.name}</span>
            <button onClick={() => setChatFile(null)}>×</button>
          </div>
        )}

        <div className="chat-input-row">
          <input
            type="file"
            ref={chatFileInputRef}
            accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html"
            style={{ display: "none" }}
            onChange={(e) => setChatFile(e.target.files[0] || null)}
          />
          <button
            className="attach-btn"
            onClick={() => chatFileInputRef.current.click()}
          >
            <FiPaperclip />
          </button>
          <button
            className={listening ? "mic-btn listening" : "mic-btn"}
            onClick={handleMic}
          >
            <FiMic />
          </button>
          <input
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder={
              listening
                ? "Listening... speak now"
                : chatFile
                  ? "Ask about this document..."
                  : "Ask anything..."
            }
          />
          <button onClick={handleSend} disabled={loading}>
            Send
          </button>
        </div>
      </div>
    </div>
  );
}