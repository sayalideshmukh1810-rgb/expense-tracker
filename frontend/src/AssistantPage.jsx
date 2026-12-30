import { useEffect, useRef, useState } from "react";
import { askAssistant } from "./api";

const SUGGESTIONS = [
  "How much have I spent this month?",
  "Which category did I spend the most on this month?",
  "Am I over budget anywhere?",
  "How does this month compare with last month?",
];

const TOOL_LABELS = {
  spending_summary: "monthly summary",
  spending_by_category: "category breakdown",
  budget_status: "budget status",
};

function sourcesText(tools) {
  return [...new Set(tools)].map((t) => TOOL_LABELS[t] ?? t).join(", ");
}

export default function AssistantPage() {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    if (messages.length > 0) endRef.current?.scrollIntoView({ block: "nearest" });
  }, [messages, loading]);

  async function send(text) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setQuestion("");
    setLoading(true);
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    try {
      const reply = await askAssistant(trimmed);
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: reply.answer, verified: reply.verified, tools: reply.tools_used },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", text: err.message, failed: true }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="card chat">
      <div className="chat-log" aria-live="polite">
        {messages.length === 0 && (
          <div className="chat-empty">
            <h2>Ask about your spending</h2>
            <p className="muted">
              Answers come from your own expenses, and every number is checked against your data before you see it.
            </p>
            <div className="chips">
              {SUGGESTIONS.map((s) => (
                <button key={s} type="button" className="chip" onClick={() => send(s)}>{s}</button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}${m.failed ? " failed" : ""}`}>
            <p>{m.text}</p>
            {m.verified && m.tools?.length > 0 && (
              <span className="verified">✓ Numbers checked against your {sourcesText(m.tools)}</span>
            )}
          </div>
        ))}
        {loading && <div className="bubble assistant pending">Checking your expenses…</div>}
        <div ref={endRef} />
      </div>

      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault();
          send(question);
        }}
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. How much did I spend on food in November?"
          aria-label="Your question"
          maxLength={500}
        />
        <button type="submit" disabled={loading || !question.trim()}>Ask</button>
      </form>
    </div>
  );
}
