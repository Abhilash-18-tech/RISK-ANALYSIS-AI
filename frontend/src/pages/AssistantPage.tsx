import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowUp, Bot, ChevronDown, CircleHelp, Sparkles, UserRound } from "lucide-react";
import { askAssistant } from "../api/analysis";
import { getErrorMessage } from "../api/client";
import { useAppContext } from "../context/AppContext";
import { ErrorState, EvidenceList, LoadingState, PageHeader, SourceList } from "../components/ui";

const suggestedQuestions = [
  "Are we on track?",
  "What are our biggest risks?",
  "Which deliverables are pending?",
  "What blockers are unresolved?",
  "Which milestones are approaching?",
  "What actions should the team prioritize?",
];

export function AssistantPage() {
  const { chat, addChatTurn } = useAppContext();
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ behavior: "smooth" });
  }, [chat, loading]);

  async function submit(event?: FormEvent<HTMLFormElement>, preset?: string) {
    event?.preventDefault();
    const text = (preset ?? question).trim();
    if (!text || loading) return;
    setLoading(true);
    setError("");
    try {
      const response = await askAssistant({ question: text, top_k: 10 });
      addChatTurn({ question: text, response });
      setQuestion("");
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setLoading(false);
    }
  }

  return <>
    <PageHeader eyebrow="PROJECT Q&A" title="AI assistant" description="Ask questions grounded in indexed project documents. Answers include source quotes and confidence." />
    <div className="assistant-shell">
      <div className="assistant-topline"><span className="assistant-status"><i /> Evidence retrieval enabled</span><span className="muted">Conversation stays in this browser session</span></div>
      <div className="chat-scroll">
        {!chat.length && <div className="assistant-welcome">
          <div className="assistant-orb"><Bot size={24} /></div>
          <p className="eyebrow">PROJECTPULSE ASSISTANT</p>
          <h2>Ask your project anything.</h2>
          <p>Answers are generated from retrieved source excerpts. If evidence is insufficient, the assistant will say so.</p>
          <div className="suggestion-grid">{suggestedQuestions.map((item) => <button key={item} onClick={() => void submit(undefined, item)} disabled={loading}><span>{item}</span><ArrowUp size={14} /></button>)}</div>
        </div>}
        {chat.map((turn, index) => <div className="chat-turn" key={`${turn.question}-${index}`}>
          <div className="chat-message user-message"><span className="chat-avatar user-avatar"><UserRound size={15} /></span><div className="message-body"><span className="message-label">You</span><p>{turn.question}</p></div></div>
          <div className="chat-message assistant-message"><span className="chat-avatar bot-avatar"><Sparkles size={15} /></span><div className="message-body"><div className="message-label">Project assistant <span className={`confidence ${turn.response.answer.confidence}`}>{turn.response.answer.confidence.replaceAll("_", " ")}</span></div><p className="assistant-answer">{turn.response.answer.answer}</p>
            {turn.response.answer.limitations.length > 0 && <div className="limitation-list"><CircleHelp size={14} />{turn.response.answer.limitations.map((limitation, itemIndex) => <span key={itemIndex}>{limitation}</span>)}</div>}
            <EvidenceList evidence={turn.response.answer.evidence} />
            <details className="sources-disclosure"><summary>Source documents ({turn.response.source_documents.length}) <ChevronDown size={14} /></summary><SourceList sources={turn.response.source_documents} /></details>
          </div></div>
        </div>)}
        {loading && <div className="chat-message assistant-message"><span className="chat-avatar bot-avatar"><Sparkles size={15} /></span><div className="message-body"><span className="message-label">Project assistant</span><LoadingState label="Searching evidence and drafting a grounded answer" /></div></div>}
        <div ref={endRef} />
      </div>
      {error && <div className="assistant-error"><ErrorState message={error} /></div>}
      <form className="chat-composer" onSubmit={(event) => void submit(event)}>
        <textarea value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); void submit(); } }} placeholder="Ask a question about this project…" aria-label="Ask the project assistant" maxLength={2000} rows={2} />
        <div className="composer-footer"><span>Enter to send · Shift + Enter for a new line · {question.length}/2000</span><button type="submit" className="send-button" disabled={loading || !question.trim()} aria-label="Send message"><ArrowUp size={17} /></button></div>
      </form>
    </div>
  </>;
}
