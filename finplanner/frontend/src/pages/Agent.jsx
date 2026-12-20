import { useEffect, useRef, useState } from "react";
import { FiMic, FiSend } from "react-icons/fi";
import { FaRobot } from "react-icons/fa6";
import { askAgent } from "../services/agentService";

const STORAGE_KEY = "finplanner-agent-messages";

function loadMessages() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
  } catch {
    return [];
  }
}

export default function Agent() {
  const [messages, setMessages] = useState(loadMessages);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);

  const recognitionRef = useRef(null);
  const messagesBoxRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => {
    const box = messagesBoxRef.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [messages, loading]);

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

  function handleCancel() {
    abortRef.current?.abort();
  }

  async function handleSend(text) {
    const question = (text ?? prompt).trim();
    if (!question || loading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", text: question },
    ]);
    setPrompt("");
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const result = await askAgent(question, controller.signal);
      setMessages((previous) => [
        ...previous,
        {
          role: "agent",
          text: result.response,
          toolsUsed: result.tools_used || [],
          stoppedReason: result.stopped_reason,
        },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "agent",
          text:
            error.name === "AbortError"
              ? "Agent request cancelled."
              : `Error: ${error.message}`,
        },
      ]);
    } finally {
      abortRef.current = null;
      setLoading(false);
    }
  }

  return (
    <div className="agents-page">
      <div className="chat-hero">
        <div>
          <h2>AI Agent</h2>
          <p>Checks balances, spending and documents with tools</p>
        </div>
        <button
          className="chat-clear"
          onClick={handleClear}
          disabled={!messages.length || loading}
        >
          Clear
        </button>
      </div>

      <div className="chat-messages" ref={messagesBoxRef}>
        {!messages.length && !loading && (
          <div className="chat-empty">
            <p className="chat-empty-title">
              What should I check?
            </p>
            <p className="chat-empty-sub">
              Ask about balances, spending or documents.
            </p>
            <div className="chat-suggestions">
              {[
                ["Balance", "What is my account balance?"],
                [
                  "Spending",
                  "How much did I spend this month?",
                ],
                [
                  "Documents",
                  "What does the expense policy say?",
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

              {message.toolsUsed?.length > 0 && (
                <div className="chat-sources">
                  <span className="chat-sources-title">Checked:</span>
                  {message.toolsUsed.map((tool) => (
                    <span key={tool} className="chat-source">
                      {tool}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-row agent">
            <div className="chat-avatar">
              <FaRobot />
            </div>
            <div className="chat-agent">
              <p className="chat-text">Agent is checking...</p>
              <span className="typing-dots">
                <span />
                <span />
                <span />
              </span>
              <button
                className="chat-clear"
                onClick={handleCancel}
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="chat-input-row">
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
              : "Ask the finance agent..."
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