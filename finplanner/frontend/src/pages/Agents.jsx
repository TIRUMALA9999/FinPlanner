import { useEffect, useRef, useState } from "react";
import { FiMic, FiPaperclip, FiSend } from "react-icons/fi";
import { FaRobot } from "react-icons/fa6";
import { askDocument, sendFeedback, streamChat } from "../services/chatService";

export default function Agents() {
  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [chatFile, setChatFile] = useState(null);
  const [listening, setListening] = useState(false);
  const chatFileInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const messagesBoxRef = useRef(null);

  useEffect(() => {
    const box = messagesBoxRef.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [messages, waiting]);

  function handleMic() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Voice input is not supported in this browser. Use Chrome.");
      return;
    }
    if (listening) { recognitionRef.current?.stop(); return; }
    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onresult = (event) => {
      setPrompt(Array.from(event.results).map((r) => r[0].transcript).join(""));
    };
    recognition.onend = () => setListening(false);
    recognition.onerror = () => setListening(false);
    recognitionRef.current = recognition;
    recognition.start();
    setListening(true);
  }

  async function handleSend(text) {
    const question = (text ?? prompt).trim();
    if (!question || loading) return;
    const attachedFile = chatFile;
    setMessages((prev) => [...prev, {
      role: "user",
      text: attachedFile ? `📄 ${attachedFile.name} — ${question}` : question,
    }]);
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
      if (firstChunk) { firstChunk = false; setWaiting(false); }
      if (data.error) {
        setMessages((prev) => [...prev, { role: "agent", text: `Error: ${data.error}` }]);
      } else if (data.response) {
        setMessages((prev) => {
          const last = prev[prev.length - 1];
          if (last && last.role === "agent" && last.streaming) {
            const updated = [...prev];
            updated[updated.length - 1] = { ...last, text: last.text + data.response };
            return updated;
          }
          return [...prev, {
            role: "agent", text: data.response, streaming: true,
            sources: pendingSources, traceId: pendingTraceId, question,
          }];
        });
      }
    };

    try {
      if (attachedFile) await askDocument(attachedFile, question, onChunk);
      else await streamChat(question, onChunk, onSources);
    } catch (error) {
      setMessages((prev) => [...prev, { role: "agent", text: `Error: ${error.message}` }]);
    } finally {
      setLoading(false);
      setWaiting(false);
      setMessages((prev) => prev.map((m) => (m.streaming ? { ...m, streaming: false } : m)));
    }
  }

  async function handleFeedback(message, rating) {
    try {
      await sendFeedback(message.traceId, rating, message.question, message.text);
      setMessages((prev) => prev.map((m) => (m === message ? { ...m, feedback: rating } : m)));
    } catch {
      alert("Feedback failed");
    }
  }

  return (
    <div className="agents-page">
      <div className="chat-hero">
        <div className="chat-hero-icon"><FaRobot /></div>
        <div>
          <h2>RAG Chatbot</h2>
          <p>Ask anything about your ingested documents</p>
        </div>
        <button className="chat-clear" onClick={() => setMessages([])} disabled={messages.length === 0}>
          Clear
        </button>
      </div>

      <div className="chat-messages" ref={messagesBoxRef}>
        {messages.length === 0 && !waiting && (
          <div className="chat-empty">
            <p className="chat-empty-title">What's on your mind today?</p>
            <div className="chat-suggestions">
              {["What is the expense policy?", "How many leave days do I get?", "How much should I save every month?"].map((q) => (
                <button key={q} onClick={() => handleSend(q)}>{q}</button>
              ))}
            </div>
          </div>
        )}
        {messages.map((message, index) => (
          <div key={index} className={`chat-row ${message.role}`}>
            {message.role === "agent" && <div className="chat-avatar"><FaRobot /></div>}
            <div className={message.role === "user" ? "chat-user" : "chat-agent"}>
              <p className="chat-text">{message.text}</p>
              {message.sources && message.sources.length > 0 && (
                <div className="chat-sources">
                  <span className="chat-sources-title">Sources:</span>
                  {message.sources.map((source, i) => (
                    <span key={i} className="chat-source">
                      {source.filename}#{source.chunk_index}
                      {typeof source.score === "number" && ` (${source.score.toFixed(3)})`}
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
          </div>
        ))}
        {waiting && (
          <div className="chat-row agent">
            <div className="chat-avatar"><FaRobot /></div>
            <div className="chat-agent"><p className="chat-text">Thinking...</p></div>
          </div>
        )}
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
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm"
          style={{ display: "none" }}
          onChange={(e) => setChatFile(e.target.files[0] || null)}
        />
        <button className="attach-btn" onClick={() => chatFileInputRef.current.click()}>
          <FiPaperclip />
        </button>
        <button className={listening ? "mic-btn listening" : "mic-btn"} onClick={handleMic}>
          <FiMic />
        </button>
        <input
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
          placeholder={listening ? "Listening... speak now" : chatFile ? "Ask about this document..." : "Ask anything..."}
        />
        <button className="chat-send" onClick={() => handleSend()} disabled={loading}>
          <FiSend />
        </button>
      </div>
    </div>
  );
}