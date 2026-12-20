import { useEffect, useRef, useState } from "react";
import { FiMic, FiPaperclip, FiSend } from "react-icons/fi";
import { FaRobot } from "react-icons/fa6";
import {
  askDocument,
  sendFeedback,
  streamChat,
} from "../services/chatService";

const STORAGE_KEY = "finplanner-chat-messages";

function loadMessages() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
  } catch {
    return [];
  }
}

export default function Chatbot() {
  const [messages, setMessages] = useState(loadMessages);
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

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  function handleClear() {
    setMessages([]);
    localStorage.removeItem(STORAGE_KEY);
  }

  function handleMic() {
    const SR =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return alert("Voice input needs Chrome.");
    if (listening) return recognitionRef.current?.stop();

    const recognition = new SR();
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onresult = (event) =>
      setPrompt(
        Array.from(event.results)
          .map((result) => result[0].transcript)
          .join("")
      );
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

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        text: attachedFile
          ? `📄 ${attachedFile.name} — ${question}`
          : question,
      },
    ]);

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
        setMessages((previous) => [
          ...previous,
          { role: "agent", text: `Error: ${data.error}` },
        ]);
      } else if (data.response) {
        setMessages((previous) => {
          const last = previous[previous.length - 1];

          if (last?.role === "agent" && last.streaming) {
            const updated = [...previous];
            updated[updated.length - 1] = {
              ...last,
              text: last.text + data.response,
            };
            return updated;
          }

          return [
            ...previous,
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
      setMessages((previous) => [
        ...previous,
        { role: "agent", text: `Error: ${error.message}` },
      ]);
    } finally {
      setLoading(false);
      setWaiting(false);
      setMessages((previous) =>
        previous.map((message) =>
          message.streaming
            ? { ...message, streaming: false }
            : message
        )
      );
    }
  }

  async function handleFeedback(message, rating) {
    try {
      await sendFeedback(
        message.traceId,
        rating,
        message.question,
        message.text
      );
      setMessages((previous) =>
        previous.map((item) =>
          item === message ? { ...item, feedback: rating } : item
        )
      );
    } catch {
      alert("Feedback failed");
    }
  }

  return (
    <div className="agents-page">
      <div className="chat-hero">
        <div>
          <h2>AI Chatbot</h2>
          <p>Ask about your documents · answers cite sources</p>
        </div>
        <button
          className="chat-clear"
          onClick={handleClear}
          disabled={!messages.length}
        >
          Clear
        </button>
      </div>

      <div className="chat-messages" ref={messagesBoxRef}>
        {!messages.length && !waiting && (
          <div className="chat-empty">
            <p className="chat-empty-title">
              What's on your mind today?
            </p>
            <p className="chat-empty-sub">
              Pick a question, attach a document, or type below.
            </p>
            <div className="chat-suggestions">
              {[
                ["Policy", "What is the expense policy?"],
                ["HR", "How many leave days do I get?"],
                [
                  "Savings",
                  "How much should I save every month?",
                ],
              ].map(([label, question]) => (
                <button
                  key={question}
                  onClick={() => handleSend(question)}
                >
                  <span className="suggestion-label">{label}</span>
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message, index) => (
          <div key={index} className={`chat-row ${message.role}`}>
            {message.role === "agent" && (
              <div className="chat-avatar">
                <FaRobot />
              </div>
            )}

            <div
              className={
                message.role === "user" ? "chat-user" : "chat-agent"
              }
            >
              <p className="chat-text">{message.text}</p>

              {message.sources?.length > 0 && (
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

              {message.role === "agent" &&
                message.traceId &&
                !message.streaming && (
                  <div className="feedback-row">
                    {message.feedback ? (
                      <span>
                        {message.feedback === "up"
                          ? "👍 Thanks"
                          : "👎 Noted"}
                      </span>
                    ) : (
                      <>
                        <button
                          onClick={() =>
                            handleFeedback(message, "up")
                          }
                        >
                          👍
                        </button>
                        <button
                          onClick={() =>
                            handleFeedback(message, "down")
                          }
                        >
                          👎
                        </button>
                      </>
                    )}
                  </div>
                )}
            </div>
          </div>
        ))}

        {waiting && (
          <div className="chat-row agent">
            <div className="chat-avatar">
              <FaRobot />
            </div>
            <div className="chat-agent">
              <span className="typing-dots">
                <span />
                <span />
                <span />
              </span>
            </div>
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
          style={{ display: "none" }}
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm"
          onChange={(event) =>
            setChatFile(event.target.files[0] || null)
          }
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
          onChange={(event) => setPrompt(event.target.value)}
          onKeyDown={(event) =>
            event.key === "Enter" && handleSend()
          }
          placeholder={
            listening
              ? "Listening... speak now"
              : chatFile
                ? "Ask about this document..."
                : "Ask anything..."
          }
        />
        <button
          className="chat-send"
          onClick={() => handleSend()}
          disabled={loading}
        >
          <FiSend />
        </button>
      </div>
    </div>
  );
}