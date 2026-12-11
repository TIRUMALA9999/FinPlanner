import { useRef, useState } from "react";
import { FiMic, FiPaperclip } from "react-icons/fi";
import { streamChat, streamDocumentChat } from "../services/chatService";

export default function Agents() {
  const [messages, setMessages] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const [file, setFile] = useState(null);
  const [listening, setListening] = useState(false);
  const fileInputRef = useRef(null);
  const recognitionRef = useRef(null);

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
    const attachedFile = file;
    const userText = attachedFile
      ? `📄 ${attachedFile.name} — ${question}`
      : question;

    setMessages((prev) => [...prev, { role: "user", text: userText }]);
    setPrompt("");
    setFile(null);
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
        await streamDocumentChat(attachedFile, question, onChunk);
      } else {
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

      {file && (
        <div className="file-chip">
          <span>📄 {file.name}</span>
          <button onClick={() => setFile(null)}>×</button>
        </div>
      )}

      <div className="chat-input-row">
        <input
          type="file"
          ref={fileInputRef}
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html"
          style={{ display: "none" }}
          onChange={(e) => setFile(e.target.files[0] || null)}
        />
        <button
          className="attach-btn"
          onClick={() => fileInputRef.current.click()}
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
              : file
                ? "Ask about the document..."
                : "Ask anything..."
          }
        />
        <button onClick={handleSend} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  );
}