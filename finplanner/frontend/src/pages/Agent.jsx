import { useEffect, useRef, useState } from "react";
import {
  FiCheck,
  FiCopy,
  FiDownload,
  FiMic,
  FiPaperclip,
  FiSend,
  FiThumbsDown,
  FiThumbsUp,
} from "react-icons/fi";
import { FaRobot } from "react-icons/fa6";
import { useDashboard } from "../context/DashboardContext";
import {
  confirmAgentTransaction,
  getAgentMediaObjectUrl,
  getAgentPlan,
  sendAgentFeedback,
  streamAgent,
  undoAgentTransaction,
} from "../services/agentService";

const STORAGE_KEY = "finplanner-agent-messages";

const FEEDBACK_REASONS = [
  ["wrong_number", "Wrong number"],
  ["wrong_tool", "Wrong tool"],
  ["incomplete", "Incomplete"],
  ["too_much_information", "Too much information"],
  ["other", "Other"],
];

function loadMessages() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
  } catch {
    return [];
  }
}

function useAgentMedia(url) {
  const [mediaUrl, setMediaUrl] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let objectUrl = "";
    let cancelled = false;

    async function loadMedia() {
      try {
        objectUrl = await getAgentMediaObjectUrl(url);
        if (!cancelled) setMediaUrl(objectUrl);
      } catch (loadError) {
        if (!cancelled) setError(loadError.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadMedia();

    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [url]);

  return { mediaUrl, error, loading };
}

function AudioArtifact({ artifact }) {
  const { mediaUrl, error, loading } = useAgentMedia(artifact.url);

  return (
    <div className="agent-audio-artifact">
      {artifact.text && (
        <p className="agent-audio-text">{artifact.text}</p>
      )}
      {loading && <p className="agent-audio-status">Loading audio...</p>}
      {error && <p className="agent-audio-error">{error}</p>}
      {mediaUrl && (
        <audio controls src={mediaUrl}>
          Your browser does not support audio playback.
        </audio>
      )}
      {mediaUrl && (
        <a
          className="agent-feedback-button"
          href={mediaUrl}
          download="finplanner-audio.wav"
          aria-label="Download audio"
          title="Download audio"
        >
          <FiDownload />
        </a>
      )}
    </div>
  );
}

function ImageArtifact({ artifact }) {
  const { mediaUrl, error, loading } = useAgentMedia(artifact.url);

  return (
    <div className="agent-image-artifact">
      {loading && <p className="agent-image-status">Loading image...</p>}
      {error && <p className="agent-image-error">{error}</p>}
      {mediaUrl && (
        <img
          className="agent-generated-image"
          src={mediaUrl}
          alt={artifact.text || "Generated image"}
        />
      )}
      {artifact.text && (
        <p className="agent-image-text">{artifact.text}</p>
      )}
      {mediaUrl && (
        <a
          className="agent-feedback-button"
          href={mediaUrl}
          download="finplanner-image.png"
          aria-label="Download image"
          title="Download image"
        >
          <FiDownload />
        </a>
      )}
    </div>
  );
}

function TransactionProposal({ artifact, onUpdate, refreshDashboard }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const status = artifact.status || "pending";
  const direction = artifact.amount < 0 ? "Expense" : "Income";
  const amount = Math.abs(artifact.amount).toLocaleString();

  async function handleConfirm() {
    if (busy || status !== "pending") return;
    setBusy(true);
    setError("");
    try {
      const result = await confirmAgentTransaction(artifact);
      onUpdate({
        status: "confirmed",
        transaction_id: result.id,
        duplicate: result.duplicate,
      });
      await refreshDashboard?.();
    } catch (confirmError) {
      setError(confirmError.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleUndo() {
    if (busy || status !== "confirmed") return;
    setBusy(true);
    setError("");
    try {
      await undoAgentTransaction(artifact.transaction_id);
      onUpdate({ status: "undone" });
      await refreshDashboard?.();
    } catch (undoError) {
      setError(undoError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="agent-transaction-proposal"
      role="alertdialog"
      aria-label="Transaction proposal"
    >
      <p className="agent-proposal-title">Confirm transaction</p>
      <dl className="agent-proposal-details">
        <div><dt>Name</dt><dd>{artifact.name}</dd></div>
        <div><dt>Amount</dt><dd>{direction} {amount}</dd></div>
        <div><dt>Tag</dt><dd>{artifact.tag}</dd></div>
        <div><dt>Account</dt><dd>{artifact.account_name}</dd></div>
        <div>
          <dt>Date</dt>
          <dd>{artifact.date_display || artifact.date}</dd>
        </div>
      </dl>

      {status === "pending" && (
        <div className="agent-plan-actions">
          <button
            className="agent-plan-proceed"
            disabled={busy}
            onClick={handleConfirm}
          >
            {busy ? "Saving..." : "Confirm"}
          </button>
          <button
            className="chat-clear"
            disabled={busy}
            onClick={() => onUpdate({ status: "cancelled" })}
          >
            Cancel
          </button>
        </div>
      )}
      {status === "confirmed" && (
        <div className="agent-plan-actions">
          <span className="agent-proposal-saved">
            {artifact.duplicate
              ? "Already saved. No duplicate was created."
              : "Transaction saved."}
          </span>
          <button
            className="chat-clear"
            disabled={busy}
            onClick={handleUndo}
          >
            {busy ? "Undoing..." : "Undo"}
          </button>
        </div>
      )}
      {status === "cancelled" && (
        <p className="agent-proposal-status">
          Cancelled. Nothing was saved.
        </p>
      )}
      {status === "undone" && (
        <p className="agent-proposal-status">
          Transaction removed.
        </p>
      )}
      {error && <p className="agent-feedback-error">{error}</p>}
    </div>
  );
}

function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <button
      type="button"
      className="agent-feedback-button"
      aria-label={copied ? "Copied" : "Copy answer"}
      title={copied ? "Copied" : "Copy answer"}
      onClick={handleCopy}
    >
      {copied ? <FiCheck /> : <FiCopy />}
    </button>
  );
}

function FeedbackControls({ message, prompt, onFeedback }) {
  const [showReasons, setShowReasons] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  if (!prompt) return null;

  if (message.feedback) {
    return (
      <div className="agent-feedback">
        <div className="agent-feedback-actions">
          <CopyButton text={message.text} />
        </div>
        <p className="agent-feedback-thanks">
          Thanks for your feedback.
        </p>
      </div>
    );
  }

  async function saveFeedback(rating, reason = null) {
    setSaving(true);
    setError("");

    try {
      await sendAgentFeedback({
        prompt,
        response: message.text,
        tools_used: message.toolsUsed || [],
        rating,
        reason,
      });
      onFeedback({ rating, reason });
    } catch (feedbackError) {
      setError(feedbackError.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="agent-feedback">
      <div className="agent-feedback-actions">
        <CopyButton text={message.text} />
        <button
          type="button"
          className="agent-feedback-button"
          aria-label="Good answer"
          disabled={saving}
          onClick={() => saveFeedback("up")}
        >
          <FiThumbsUp />
        </button>
        <button
          type="button"
          className="agent-feedback-button"
          aria-label="Bad answer"
          disabled={saving}
          onClick={() => setShowReasons(true)}
        >
          <FiThumbsDown />
        </button>
      </div>

      {showReasons && (
        <div className="agent-feedback-reasons">
          {FEEDBACK_REASONS.map(([reason, label]) => (
            <button
              key={reason}
              type="button"
              className="agent-feedback-reason"
              disabled={saving}
              onClick={() => saveFeedback("down", reason)}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {error && <p className="agent-feedback-error">{error}</p>}
    </div>
  );
}

export default function Agent() {
  const dashboard = useDashboard();
  const refreshDashboard = dashboard?.refreshDashboard;
  const [messages, setMessages] = useState(loadMessages);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [pendingPlan, setPendingPlan] = useState(null);
  const [streamStatus, setStreamStatus] = useState("");
  const [streamText, setStreamText] = useState("");
  const [agentFile, setAgentFile] = useState(null);

  const recognitionRef = useRef(null);
  const messagesBoxRef = useRef(null);
  const abortRef = useRef(null);
  const agentFileInputRef = useRef(null);

  useEffect(() => {
    const box = messagesBoxRef.current;
    if (box) box.scrollTop = box.scrollHeight;
  }, [messages, loading, pendingPlan, streamStatus, streamText]);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(messages));
  }, [messages]);

  function handleClear() {
    setMessages([]);
    setPendingPlan(null);
    setStreamStatus("");
    setStreamText("");
    setAgentFile(null);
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

  function handleFeedback(index, feedback) {
    setMessages((previous) =>
      previous.map((message, messageIndex) =>
        messageIndex === index ? { ...message, feedback } : message
      )
    );
  }

  function handleProposalUpdate(messageIndex, proposalId, update) {
    setMessages((previous) =>
      previous.map((message, index) => {
        if (index !== messageIndex) return message;
        return {
          ...message,
          artifacts: (message.artifacts || []).map((artifact) =>
            artifact.proposal_id === proposalId
              ? { ...artifact, ...update }
              : artifact
          ),
        };
      })
    );
  }

  async function executeQuestion(question, file = null) {
    setLoading(true);
    setStreamStatus("Checking your information...");
    setStreamText("");

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const result = await streamAgent(
        question,
        controller.signal,
        (event) => {
          if (event.type === "status") {
            setStreamStatus(event.message);
          }
          if (event.type === "token") {
            setStreamText((previous) => previous + event.text);
          }
        },
        file
      );

      setMessages((previous) => [
        ...previous,
        {
          role: "agent",
          text: result.response,
          prompt: question,
          toolsUsed: result.tools_used || [],
          artifacts: result.artifacts || [],
          uncertainty: result.uncertainty || null,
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
      setStreamStatus("");
      setStreamText("");
    }
  }

  async function handleSend(text) {
    const attachedFile = text === undefined ? agentFile : null;
    const question =
      (text ?? prompt).trim() ||
      (attachedFile ? "Summarize this attachment." : "");
    if (!question || loading || pendingPlan) return;

    setMessages((previous) => [
      ...previous,
      {
        role: "user",
        text: attachedFile
          ? `📎 ${attachedFile.name}\n${question}`
          : question,
      },
    ]);
    setPrompt("");
    setAgentFile(null);
    setLoading(true);
    setStreamStatus("Preparing your request...");

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const plan = await getAgentPlan(question, controller.signal);

      if (plan.requires_preview) {
        setPendingPlan({ question, file: attachedFile, ...plan });
        setLoading(false);
        setStreamStatus("");
        abortRef.current = null;
        return;
      }
    } catch (error) {
      if (error.name === "AbortError") {
        setMessages((previous) => [
          ...previous,
          { role: "agent", text: "Agent request cancelled." },
        ]);
        setLoading(false);
        setStreamStatus("");
        abortRef.current = null;
        return;
      }
    }

    abortRef.current = null;
    await executeQuestion(question, attachedFile);
  }

  async function handleProceedPlan() {
    if (!pendingPlan) return;
    const question = pendingPlan.question;
    const file = pendingPlan.file || null;
    setPendingPlan(null);
    await executeQuestion(question, file);
  }

  function handleCancelPlan() {
    setPendingPlan(null);
    setMessages((previous) => [
      ...previous,
      { role: "agent", text: "Plan cancelled. Nothing was run." },
    ]);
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
          disabled={(!messages.length && !pendingPlan) || loading}
        >
          Clear
        </button>
      </div>

      <div
        className="chat-messages"
        ref={messagesBoxRef}
        role="log"
        aria-label="Agent conversation"
        aria-live="polite"
      >
        {!messages.length && !loading && !pendingPlan && (
          <div className="chat-empty">
            <p className="chat-empty-title">What should I check?</p>
            <p className="chat-empty-sub">
              Ask about balances, spending or documents.
            </p>
            <div className="chat-suggestions">
              {[
                ["Balance", "What is my account balance?"],
                ["Spending", "How much did I spend this month?"],
                ["Documents", "What does the expense policy say?"],
                [
                  "Audio",
                  "Generate audio saying: Welcome to FinPlanner.",
                ],
                [
                  "Image",
                  "Generate an image of a green piggy bank on a white desk.",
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

              {message.uncertainty && (
                <div
                  className={`agent-uncertainty ${message.uncertainty.level}`}
                  role="note"
                >
                  <strong>Please verify:</strong>{" "}
                  {message.uncertainty.reason}
                </div>
              )}

              {message.artifacts
                ?.filter((artifact) => artifact.type === "audio")
                .map((artifact) => (
                  <AudioArtifact
                    key={artifact.media_id}
                    artifact={artifact}
                  />
                ))}

              {message.artifacts
                ?.filter((artifact) => artifact.type === "image")
                .map((artifact) => (
                  <ImageArtifact
                    key={artifact.media_id}
                    artifact={artifact}
                  />
                ))}

              {message.artifacts
                ?.filter(
                  (artifact) =>
                    artifact.type === "transaction_proposal"
                )
                .map((artifact) => (
                  <TransactionProposal
                    key={artifact.proposal_id}
                    artifact={artifact}
                    refreshDashboard={refreshDashboard}
                    onUpdate={(update) =>
                      handleProposalUpdate(
                        index,
                        artifact.proposal_id,
                        update
                      )
                    }
                  />
                ))}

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

              {message.role === "agent" && (
                <FeedbackControls
                  message={message}
                  prompt={
                    message.prompt ||
                    (messages[index - 1]?.role === "user"
                      ? messages[index - 1].text
                      : "")
                  }
                  onFeedback={(feedback) =>
                    handleFeedback(index, feedback)
                  }
                />
              )}
            </div>
          </div>
        ))}

        {pendingPlan && (
          <div className="chat-row agent">
            <div className="chat-avatar">
              <FaRobot />
            </div>
            <div
              className={`chat-agent agent-plan ${pendingPlan.risk_level || "medium"}`}
              role="alertdialog"
              aria-label="Plan preview"
            >
              <p className="agent-plan-title">Plan preview</p>
              <p className="agent-plan-risk">
                {pendingPlan.risk_level === "high"
                  ? "High risk: this may change your data."
                  : "Medium risk: please review before running."}
              </p>
              <p className="agent-plan-reason">{pendingPlan.reason}</p>
              <ol className="agent-plan-steps">
                {pendingPlan.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
              <div className="agent-plan-actions">
                <button
                  className="agent-plan-proceed"
                  onClick={handleProceedPlan}
                >
                  {pendingPlan.risk_level === "high"
                    ? "Confirm"
                    : "Proceed"}
                </button>
                <button
                  className="chat-clear"
                  onClick={handleCancelPlan}
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        )}

        {loading && (
          <div className="chat-row agent">
            <div className="chat-avatar">
              <FaRobot />
            </div>
            <div className="chat-agent">
              <p className="chat-text" role="status" aria-live="polite">
                {streamText || streamStatus || "Agent is checking..."}
              </p>
              {!streamText && (
                <span className="typing-dots">
                  <span />
                  <span />
                  <span />
                </span>
              )}
              <button
                className="chat-clear"
                onClick={handleCancel}
                aria-label="Cancel agent request"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {agentFile && (
        <div className="file-chip">
          <span>📎 {agentFile.name}</span>
          <button
            type="button"
            aria-label="Remove attachment"
            onClick={() => setAgentFile(null)}
          >
            ×
          </button>
        </div>
      )}

      <div className="chat-input-row">
        <input
          type="file"
          ref={agentFileInputRef}
          style={{ display: "none" }}
          accept=".txt,.md,.pdf,.json,.docx,.csv,.xlsx,.pptx,.html,.png,.jpg,.jpeg,.webp,.mp3,.wav,.m4a,.ogg,.mp4,.mov,.webm"
          onChange={(event) => {
            setAgentFile(event.target.files[0] || null);
            event.target.value = "";
          }}
        />
        <button
          type="button"
          className="attach-btn"
          aria-label="Attach file"
          onClick={() => agentFileInputRef.current.click()}
          disabled={loading || Boolean(pendingPlan)}
        >
          <FiPaperclip />
        </button>
        <button
          className={listening ? "mic-btn listening" : "mic-btn"}
          onClick={handleMic}
          aria-label={listening ? "Stop voice input" : "Start voice input"}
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
              : agentFile
                ? "Ask about this attachment..."
                : "Ask the finance agent..."
          }
        />
        <button
          className="chat-send"
          aria-label="Send message"
          onClick={() => handleSend()}
          disabled={loading || Boolean(pendingPlan)}
        >
          <FiSend />
        </button>
      </div>
    </div>
  );
}