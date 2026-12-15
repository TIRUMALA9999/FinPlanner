import { useEffect, useRef, useState } from "react";
import { FiMic, FiPaperclip } from "react-icons/fi";
import { askDocument, sendFeedback, streamChat, uploadDocument } from "../services/chatService";

export default function Agents() {
  const [ingestFile, setIngestFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const ingestInputRef = useRef(null);

  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [chatFile, setChatFile] = useState(null);
  const [listening, setListening] = useState(false);
  const chatFileInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, waiting]);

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
    } catch (error) {
      setUploadStatus(
        error && error.message && error.message !== "Upload failed"
          ? `❌ ${error.message}`
          : "❌ Upload failed. Check the backend is running."
      );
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
    let pendingSources = null;
    let pendingTraceId = null;
    const onSources = (sources, traceId) => {
      pendingSources = sources;
      pendingTraceId = traceId;
    };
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
          return [
            ...prev,
            {
              role: "agent",
              text: data.response,
              streaming: true,
              sources: pendingSources,
              traceId: pendingTraceId,
              question,
            },
          ];
        });
      }
    };

    try {
      if (attachedFile) {
        await askDocument(attachedFile, question, onChunk);
      } else {
        await streamChat(question, onChunk, onSources);
      }
    } catch (error) {
      setMessages((prev) => [
        ...prev,
        { role: "agent", text: `Error: ${error.message}` },
      ]);
    } finally {
      setLoading(false);
      setWaiting(false);
      setMessages((prev) =>
        prev.map((m) => (m.streaming ? { ...m, streaming: false } : m))
      );
    }
  }

  async function handleFeedback(message, rating) {
    try {
      await sendFeedback(message.traceId, rating, message.question, message.text);
      setMessages((prev) =>
        prev.map((m) => (m === message ? { ...m, feedback: rating } : m))
      );
    } catch (error) {
      alert("Feedback failed");
    }
  }

  function handleClear() {
    setMessages([]);
  }

  return (
    <div className="agents-page">
      <div className="agents-header">
        <h2>RAG Chatbot</h2>
        <button onClick={handleClear} disabled={messages.length === 0}>
          Clear
        </button>
      </div>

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

      <div className="chat-section">
        <h3>Chat</h3>
        <div className="chat-messages">
          {messages.map((message, index) => (
            <div
              key={index}
              className={message.role === "user" ? "chat-user" : "chat-agent"}
            >
              <p className="chat-text">{message.text}</p>
              {message.sources && message.sources.length > 0 && (
                <div className="chat-sources">
                  <span className="chat-sources-title">Sources:</span>
                  {message.sources.map((source, sourceIndex) => (
                    <span key={sourceIndex} className="chat-source">
                      {source.filename}#{source.chunk_index}
                      {typeof source.score === "number" &&
                        ` (${source.score.toFixed(3)})`}
                    </span>
                  ))}
                </div>
              )}
              {message.role === "agent" && message.traceId && !message.streaming && (
                <div className="feedback-row">
                  {message.feedback ? (
                    <span>{message.feedback === "up" ? "👍 Thanks" : "👎 Noted"}</span>
                  ) : (
                    <>
                      <button onClick={() => handleFeedback(message, "up")}>👍</button>
                      <button onClick={() => handleFeedback(message, "down")}>👎</button>
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
          {waiting && <p className="chat-agent">Thinking...</p>}
          <div ref={messagesEndRef} />
        </div>

        {chatFile && (
          <div className="file-chip">
            <span>📄 {chatFile.name}</span>
            <button onClick={() => setChatFile(null)}>×</button>
          </div>
        )}

        <div className="chat-input-row">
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
            type="file"
            ref={chatFileInputRef}
            accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm"
            style={{ display: "none" }}
            onChange={(e) => setChatFile(e.target.files[0] || null)}
          />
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