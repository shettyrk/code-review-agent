import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import { RefreshCcw, ThumbsDown, ThumbsUp } from "lucide-react";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8080";

type ReviewRun = {
  id: string;
  repositoryFullName: string;
  pullRequestNumber: number;
  headSha: string;
  status: string;
  riskLevel?: string;
  queuedAt?: string;
  completedAt?: string;
  failureReason?: string;
};

type Comment = {
  id: string;
  commentType: string;
  path?: string;
  line?: number;
  body: string;
  severity?: string;
  category?: string;
  feedback?: string;
  feedbackNote?: string;
};

function App() {
  const [runs, setRuns] = useState<ReviewRun[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const selected = useMemo(() => runs.find((run) => run.id === selectedId), [runs, selectedId]);

  async function loadRuns() {
    const response = await fetch(`${API_BASE}/api/admin/review-runs`);
    const data = await response.json();
    setRuns(data);
    setSelectedId((current) => current ?? data[0]?.id ?? null);
  }

  async function loadComments(runId: string) {
    const response = await fetch(`${API_BASE}/api/admin/review-runs/${runId}/comments`);
    setComments(await response.json());
  }

  async function saveFeedback(commentId: string, feedback: "up" | "down") {
    await fetch(`${API_BASE}/api/admin/comments/${commentId}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ feedback }),
    });
    if (selectedId) {
      await loadComments(selectedId);
    }
  }

  useEffect(() => {
    loadRuns();
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadComments(selectedId);
    }
  }, [selectedId]);

  return (
    <main className="shell">
      <section className="topbar">
        <div>
          <h1>AI Review Dashboard</h1>
          <p>{runs.length} recent review runs</p>
        </div>
        <button className="iconButton" onClick={loadRuns} title="Refresh runs">
          <RefreshCcw size={18} />
        </button>
      </section>

      <section className="layout">
        <aside className="runs">
          {runs.map((run) => (
            <button
              key={run.id}
              className={`runRow ${run.id === selectedId ? "active" : ""}`}
              onClick={() => setSelectedId(run.id)}
            >
              <span className={`status ${run.status.toLowerCase()}`}>{run.status}</span>
              <strong>{run.repositoryFullName}</strong>
              <span>PR #{run.pullRequestNumber}</span>
              <code>{run.headSha.slice(0, 8)}</code>
            </button>
          ))}
        </aside>

        <section className="detail">
          {selected ? (
            <>
              <div className="detailHeader">
                <div>
                  <h2>
                    {selected.repositoryFullName} #{selected.pullRequestNumber}
                  </h2>
                  <p>
                    {selected.status} · risk {selected.riskLevel ?? "pending"} ·{" "}
                    {selected.completedAt ?? selected.queuedAt}
                  </p>
                </div>
              </div>

              {selected.failureReason ? <pre className="failure">{selected.failureReason}</pre> : null}

              <div className="commentList">
                {comments.map((comment) => (
                  <article className="comment" key={comment.id}>
                    <header>
                      <span className="pill">{comment.commentType}</span>
                      <span className="pill">{comment.severity ?? "info"}</span>
                      <span className="path">
                        {comment.path ?? "summary"}
                        {comment.line ? `:${comment.line}` : ""}
                      </span>
                      <span className="spacer" />
                      <button
                        className={`iconButton small ${comment.feedback === "up" ? "selected" : ""}`}
                        onClick={() => saveFeedback(comment.id, "up")}
                        title="Mark useful"
                      >
                        <ThumbsUp size={16} />
                      </button>
                      <button
                        className={`iconButton small ${comment.feedback === "down" ? "selected" : ""}`}
                        onClick={() => saveFeedback(comment.id, "down")}
                        title="Mark not useful"
                      >
                        <ThumbsDown size={16} />
                      </button>
                    </header>
                    <p>{comment.body}</p>
                  </article>
                ))}
              </div>
            </>
          ) : (
            <div className="empty">No review runs yet.</div>
          )}
        </section>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);

