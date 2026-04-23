import { useEffect, useMemo, useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  Bot,
  CalendarDays,
  Clock3,
  FileText,
  SendHorizontal,
  Sparkles,
  Stethoscope,
  UserRound,
  UsersRound,
} from "lucide-react";
import { fetchInteraction, sendChatMessage } from "./features/interactionSlice.js";

const fields = [
  { key: "hcp_name", label: "HCP Name", icon: UserRound },
  { key: "interaction_type", label: "Interaction Type", icon: Stethoscope },
  { key: "date", label: "Date", icon: CalendarDays },
  { key: "time", label: "Time", icon: Clock3 },
  { key: "attendees", label: "Attendees", icon: UsersRound, tall: true },
  { key: "topics_discussed", label: "Topics Discussed", icon: FileText, tall: true },
  { key: "materials_shared", label: "Materials Shared", icon: FileText, tall: true },
  { key: "samples_distributed", label: "Samples Distributed", icon: FileText, tall: true },
  { key: "outcomes", label: "Outcomes", icon: Sparkles, tall: true },
  { key: "follow_up_actions", label: "Follow-up Actions", icon: Sparkles, tall: true },
];

function displayValue(value) {
  if (Array.isArray(value)) {
    return value.length ? value.join("\n") : "";
  }
  return value || "";
}

function ReadOnlyField({ field, value }) {
  const Icon = field.icon;

  return (
    <label className={`field ${field.tall ? "field--tall" : ""}`}>
      <span>
        <Icon size={15} />
        {field.label}
      </span>
      <textarea
        aria-readonly="true"
        readOnly
        tabIndex={-1}
        rows={field.tall ? 4 : 2}
        value={displayValue(value)}
      />
    </label>
  );
}

function SentimentControl({ value }) {
  return (
    <div className="sentiment" aria-label="HCP Sentiment">
      <div className="field-label">
        <Sparkles size={15} />
        HCP Sentiment
      </div>
      <div className="sentiment-options">
        {["Positive", "Neutral", "Negative"].map((option) => (
          <button
            key={option}
            className={`sentiment-option sentiment-option--${option.toLowerCase()} ${value === option ? "is-active" : ""}`}
            disabled
            type="button"
          >
            {option}
          </button>
        ))}
      </div>
    </div>
  );
}

function InteractionForm({ interaction }) {
  return (
    <section className="panel panel--form">
      <header className="panel-header">
        <div>
          <p>Interaction Details</p>
          <h1>Log Interaction</h1>
        </div>
        <div className="status-chip">AI Controlled</div>
      </header>

      <div className="form-grid">
        {fields.slice(0, 4).map((field) => (
          <ReadOnlyField key={field.key} field={field} value={interaction[field.key]} />
        ))}
      </div>

      <div className="form-stack">
        {fields.slice(4).map((field) => (
          <ReadOnlyField key={field.key} field={field} value={interaction[field.key]} />
        ))}
        <SentimentControl value={interaction.hcp_sentiment} />
        <label className="field field--tall">
          <span>
            <FileText size={15} />
            Summary
          </span>
          <textarea aria-readonly="true" readOnly tabIndex={-1} rows={4} value={displayValue(interaction.summary)} />
        </label>
      </div>
    </section>
  );
}

function Conversation({ conversation, isSending }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [conversation, isSending]);

  return (
    <div className="conversation">
      {conversation.length === 0 ? (
        <div className="empty-chat">
          <Bot size={26} />
          <span>No interaction logged yet.</span>
        </div>
      ) : (
        conversation.map((message, index) => (
          <div key={`${message.role}-${index}`} className={`message-row message-row--${message.role}`}>
            <div className="message">
              <p>{message.content}</p>
              {message.tool_name ? <span>{message.tool_name}</span> : null}
            </div>
          </div>
        ))
      )}
      {isSending ? (
        <div className="message-row message-row--assistant">
          <div className="message message--thinking">
            <span />
            <span />
            <span />
          </div>
        </div>
      ) : null}
      <div ref={bottomRef} />
    </div>
  );
}

function ChatPanel({ conversation, isSending, error }) {
  const dispatch = useDispatch();
  const [message, setMessage] = useState("");

  const canSend = useMemo(() => message.trim().length > 0 && !isSending, [message, isSending]);

  const submit = (event) => {
    event.preventDefault();
    if (!canSend) return;
    dispatch(sendChatMessage(message.trim()));
    setMessage("");
  };

  return (
    <section className="panel panel--chat">
      <header className="panel-header panel-header--chat">
        <div>
          <p>AI Assistant</p>
          <h2>Conversation</h2>
        </div>
        <Bot size={24} />
      </header>

      <Conversation conversation={conversation} isSending={isSending} />

      {error ? <div className="error-banner">{error}</div> : null}

      <form className="chat-form" onSubmit={submit}>
        <textarea
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              submit(event);
            }
          }}
          placeholder="Met Dr. Smith yesterday at 3pm, discussed Product X, shared brochure, positive sentiment"
          rows={2}
        />
        <button type="submit" disabled={!canSend} aria-label="Log interaction">
          <SendHorizontal size={18} />
          Log
        </button>
      </form>
    </section>
  );
}

export default function App() {
  const dispatch = useDispatch();
  const { data, conversation, isLoading, isSending, error } = useSelector((state) => state.interaction);

  useEffect(() => {
    dispatch(fetchInteraction());
  }, [dispatch]);

  return (
    <main className="app-shell">
      <InteractionForm interaction={data} />
      <ChatPanel conversation={conversation} isSending={isSending || isLoading} error={error} />
    </main>
  );
}

