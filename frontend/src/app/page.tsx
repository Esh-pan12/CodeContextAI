
"use client";

import { useEffect, useState } from "react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";

interface Repository {
  id: number;
  github_id: number;
  name: string;
  full_name: string;
  owner: string;
  github_url: string;
  description: string | null;
  primary_language: string | null;
  is_private: boolean;
  default_branch: string | null;
}

interface TreeItem {
  path: string;
  type: "blob" | "tree";
  size?: number;
  sha: string;
}

interface RepositoryTree {
  repository: string;
  branch: string;
  total_files: number;
  truncated: boolean;
  tree: TreeItem[];
}


interface Commit {
  sha: string;
  message: string;
  author: string;
  date: string | null;
  html_url: string;
}

interface PullRequest {
  number: number;
  title: string;
  state: string;
  user: string;
  created_at: string;
  html_url: string;
  base_branch: string;
  head_branch: string;
}
interface Issue {
  number: number;
  title: string;
  state: string;
  user: string;
  created_at: string;
  html_url: string;
  comments: number;
  labels: string[];
}

interface QASource {
  source_id: number;
  file_path: string;
  start_line: number;
  end_line: number;
  element_name?: string | null;
  content: string;
}

interface QAClaim {
  text: string;
  source_ids: number[];
  sources: QASource[];
}

interface QAResponse {
  query: string;
  repository_id: string;
  answer: string;
  claims: QAClaim[];
  sources: QASource[];
  retrieved_chunks: number;
  retry_attempted: boolean;
  evidence_found: boolean;
}

function getLanguage(filename: string): string {
  const extension = filename.split(".").pop()?.toLowerCase();

  const languages: Record<string, string> = {
    py: "python",
    js: "javascript",
    jsx: "jsx",
    ts: "typescript",
    tsx: "tsx",
    json: "json",
    css: "css",
    html: "markup",
    md: "markdown",
    sql: "sql",
    sh: "bash",
    yml: "yaml",
    yaml: "yaml",
  };

  return languages[extension || ""] || "text";
}

const API_URL = "http://127.0.0.1:8000";

export default function Home() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState("");
  const [syncMessage, setSyncMessage] = useState("");
  // Repository file explorer
  const [selectedRepo, setSelectedRepo] = useState<Repository | null>(null);
  const [repositoryTree, setRepositoryTree] = useState<RepositoryTree | null>(null);
  const [treeLoading, setTreeLoading] = useState(false);
  const [treeError, setTreeError] = useState("");
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [expandedFolders, setExpandedFolders] = useState<string[]>([]);

  const [fileContent, setFileContent] = useState<string | null>(null);
  const [fileLoading, setFileLoading] = useState(false);
  const [fileError, setFileError] = useState("");

  const [branches, setBranches] = useState<
  { name: string; commit_sha: string; protected: boolean }[]
>([]);

const [selectedBranch, setSelectedBranch] = useState("");

const [branchLoading, setBranchLoading] = useState(false);

const [commits, setCommits] = useState<Commit[]>([]);
const [commitLoading, setCommitLoading] = useState(false);
const [commitError, setCommitError] = useState("");

const [pullRequests, setPullRequests] = useState<PullRequest[]>([]);
const [prLoading, setPrLoading] = useState(false);
const [prError, setPrError] = useState("");

const [issues, setIssues] = useState<Issue[]>([]);
const [issueLoading, setIssueLoading] = useState(false);
const [issueError, setIssueError] = useState("");

// Repository indexing
const [indexing, setIndexing] = useState(false);
const [indexError, setIndexError] = useState("");
const [indexResult, setIndexResult] = useState<{
  message: string;
  repository: string;
  branch: string;
  total_tree_entries: number;
  eligible_files: number;
  repository_id: string;
  files_received: number;
  chunks_processed: number;
  chunks_stored: number;
  status: string;
} | null>(null);

// Repository Q&A
const [question, setQuestion] = useState("");
const [qaLoading, setQaLoading] = useState(false);
const [qaError, setQaError] = useState("");
const [qaResponse, setQaResponse] = useState<QAResponse | null>(null);
const [expandedSources, setExpandedSources] = useState<number[]>([]);

// Ask a question about the selected repository
async function handleAskQuestion() {
  if (!selectedRepo || !question.trim()) return;

  try {
    setQaLoading(true);
    setQaError("");
    setQaResponse(null);
    setExpandedSources([]);

    const response = await fetch(
      `${API_URL}/repositories/${selectedRepo.id}/ask`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          question: question.trim(),
        }),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to get an answer");
    }

    setQaResponse(data);
  } catch (err) {
    setQaError(
      err instanceof Error
        ? err.message
        : "Something went wrong while asking the question"
    );
  } finally {
    setQaLoading(false);
  }
}

  // Fetch repositories from PostgreSQL
  async function fetchRepositories() {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(`${API_URL}/repositories`);

      if (!response.ok) {
        throw new Error("Failed to fetch repositories");
      }

      const data = await response.json();
      setRepositories(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong"
      );
    } finally {
      setLoading(false);
    }
  }

  // Sync repositories from GitHub
  async function handleSync() {
    try {
      setSyncing(true);
      setError("");
      setSyncMessage("");

      const response = await fetch(`${API_URL}/repositories/sync`, {
        method: "POST",
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "GitHub sync failed");
      }

      setSyncMessage(
        `Sync successful! ${data.added} added, ${data.updated} updated.`
      );

      await fetchRepositories();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Something went wrong"
      );
    } finally {
      setSyncing(false);
    }
  }

// Index selected repository
async function handleIndexRepository() {
  if (!selectedRepo) return;

  try {
    setIndexing(true);
    setIndexError("");
    setIndexResult(null);

    const response = await fetch(
      `${API_URL}/repositories/${selectedRepo.id}/index?branch=${encodeURIComponent(selectedBranch)}`,
      {
        method: "POST",
        headers: {
          Accept: "application/json",
        },
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data.detail || "Repository indexing failed"
      );
    }

    setIndexResult(data);

  } catch (err) {
    setIndexError(
      err instanceof Error
        ? err.message
        : "Something went wrong during indexing"
    );
  } finally {
    setIndexing(false);
  }
}

async function handleOpenRepository(repo: Repository) {
  try {
    setSelectedRepo(repo);
    setRepositoryTree(null);
    setSelectedFile(null);
    setFileContent(null);
    setExpandedFolders([]);
    setTreeError("");
    setTreeLoading(true);

    setBranches([]);
    setSelectedBranch(repo.default_branch || "");
    setCommits([]);
    setCommitError("");

    // Fetch available branches
    setBranchLoading(true);

    const branchResponse = await fetch(
      `${API_URL}/repositories/${repo.id}/branches`
    );

    const branchData = await branchResponse.json();

    if (!branchResponse.ok) {
      throw new Error(
        branchData.detail || "Failed to fetch branches"
      );
    }

    setBranches(branchData.branches);

  } catch (err) {
    setTreeError(
      err instanceof Error ? err.message : "Something went wrong"
    );
  } finally {
    setTreeLoading(false);
    setBranchLoading(false);
  }


// Fetch repository commits
setCommitLoading(true);

try {
  const commitResponse = await fetch(
    `${API_URL}/repositories/${repo.id}/commits?branch=${encodeURIComponent(repo.default_branch || "main")}`
  );

  const commitData = await commitResponse.json();

  if (!commitResponse.ok) {
    throw new Error(
      commitData.detail || "Failed to fetch commits"
    );
  }

  setCommits(commitData.commits);

} catch (err) {
  setCommitError(
    err instanceof Error ? err.message : "Failed to load commits"
  );
} finally {
  setCommitLoading(false);
}

setPrLoading(true);
setPrError("");

try {
  const response = await fetch(
    `${API_URL}/repositories/${repo.id}/pull-requests`
  );

  if (!response.ok) {
    throw new Error("Failed to fetch pull requests");
  }

  const data = await response.json();
  setPullRequests(data.pull_requests);
} catch (err) {
  setPrError(
    err instanceof Error ? err.message : "Something went wrong"
  );
} finally {
  setPrLoading(false);
}

setIssueLoading(true);
setIssueError("");

try {
  const response = await fetch(
    `${API_URL}/repositories/${repo.id}/issues`
  );

  if (!response.ok) {
    throw new Error("Failed to fetch issues");
  }

  const data = await response.json();
  setIssues(data.issues);
} catch (err) {
  setIssueError(
    err instanceof Error ? err.message : "Something went wrong"
  );
} finally {
  setIssueLoading(false);
}

  // Fetch repository tree
  try {
    const response = await fetch(
      `${API_URL}/repositories/${repo.id}/tree`
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to fetch repository files");
    }

    setRepositoryTree(data);

  } catch (err) {
    setTreeError(
      err instanceof Error ? err.message : "Something went wrong"
    );
  }
}


async function handleBranchChange(branch: string) {
  if (!selectedRepo) return;

  try {
    setSelectedBranch(branch);
    setTreeLoading(true);
    setTreeError("");
    setRepositoryTree(null);
    setSelectedFile(null);
    setFileContent(null);
    setExpandedFolders([]);

    const response = await fetch(
      `${API_URL}/repositories/${selectedRepo.id}/tree?branch=${encodeURIComponent(branch)}`
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to fetch branch files");
    }

    setRepositoryTree(data);

    // Fetch commits for the selected branch
    setCommitLoading(true);
    setCommitError("");

    try {
      const commitResponse = await fetch(
        `${API_URL}/repositories/${selectedRepo.id}/commits?branch=${encodeURIComponent(branch)}`
      );

      const commitData = await commitResponse.json();

      if (!commitResponse.ok) {
        throw new Error(
          commitData.detail || "Failed to fetch commits"
        );
      }

      setCommits(commitData.commits);

    } catch (err) {
      setCommitError(
        err instanceof Error ? err.message : "Failed to load commits"
      );
    } finally {
      setCommitLoading(false);
    }


  } catch (err) {
    setTreeError(
      err instanceof Error ? err.message : "Something went wrong"
    );
  } finally {
    setTreeLoading(false);
  }
}


// Fetch selected file's source code
async function handleOpenFile(path: string) {
  if (!selectedRepo) return;

  try {
    setSelectedFile(path);
    setFileContent(null);
    setFileError("");
    setFileLoading(true);

    const params = new URLSearchParams({
  path,
  branch: selectedBranch,
});

    const response = await fetch(
      `${API_URL}/repositories/${selectedRepo.id}/file?${params.toString()}`
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Failed to fetch file content");
    }

    setFileContent(data.content);
  } catch (err) {
    setFileError(
      err instanceof Error ? err.message : "Something went wrong"
    );
  } finally {
    setFileLoading(false);
  }
}
// Expand or collapse a folder
function toggleFolder(path: string) {
  setExpandedFolders((current) =>
    current.includes(path)
      ? current.filter((folder) => folder !== path)
      : [...current, path]
  );
}
  useEffect(() => {
    fetchRepositories();
  }, []);

  // Render repository folders and files recursively
function renderTree(parentPath = "") {
  const prefix = parentPath ? `${parentPath}/` : "";

  const children = repositoryTree?.tree.filter((item) => {
    if (!item.path.startsWith(prefix)) return false;

    const remainingPath = item.path.slice(prefix.length);

    return remainingPath.length > 0 && !remainingPath.includes("/");
  }) || [];

  return (
    <div className="space-y-1">
      {children.map((item) => (
        <div key={item.path}>
          {item.type === "tree" ? (
            <>
              <button
                onClick={() => toggleFolder(item.path)}
                className="flex items-center gap-2 w-full text-left px-3 py-2 rounded-lg text-sm text-zinc-300 hover:bg-zinc-800 transition"
              >
                <span className="text-violet-400">
                  {expandedFolders.includes(item.path) ? "📂" : "📁"}
                </span>

                {item.path.split("/").pop()}
              </button>

              {expandedFolders.includes(item.path) && (
                <div className="ml-5 pl-3 border-l border-zinc-800">
                  {renderTree(item.path)}
                </div>
              )}
            </>
          ) : (
            <button
              onClick={() => handleOpenFile(item.path)}
              className={`flex items-center gap-2 w-full text-left px-3 py-2 rounded-lg text-sm transition ${
                selectedFile === item.path
                  ? "bg-violet-500/15 text-violet-300"
                  : "text-zinc-400 hover:bg-zinc-800 hover:text-white"
              }`}
            >
              <span>📄</span>
              {item.path.split("/").pop()}
            </button>
          )}
        </div>
      ))}
    </div>
  );
}

  return (
    <div className="min-h-screen bg-[#09090b] text-white flex">

      {/* Sidebar */}
      <aside className="w-64 border-r border-zinc-800 p-6 hidden md:flex flex-col">

        <h1 className="text-xl font-bold tracking-tight">
          CodeContext<span className="text-violet-400">AI</span>
        </h1>

        <p className="text-xs text-zinc-500 mt-2">
          Understand your codebase
        </p>

        <nav className="mt-12 space-y-3">

          <a
            href="#overview"
            className="block bg-violet-500/15 text-violet-300 rounded-lg px-4 py-3 hover:bg-violet-500/25 transition"
          >
            ◈ Dashboard
          </a>

          <a
            href="#repositories"
            className="block text-zinc-400 hover:text-white hover:bg-zinc-800 rounded-lg px-4 py-3 transition"
          >
            ◇ Repositories
          </a>

          <div className="text-zinc-500 px-4 py-3">
            ◇ Documentation
            <span className="text-xs ml-2">Soon</span>
          </div>

          <div className="text-zinc-500 px-4 py-3">
            ◇ Settings
            <span className="text-xs ml-2">Soon</span>
          </div>

        </nav>

        <div className="mt-auto border-t border-zinc-800 pt-5">
          <p className="text-sm text-zinc-400">Developed by</p>
          <p className="font-medium mt-1">Esha Pansare</p>
        </div>

      </aside>

      {/* Main content */}
      <main className="flex-1 p-6 md:p-10">

        {/* Header */}
        <header
          id="overview"
          className="flex flex-wrap justify-between items-center gap-4"
        >
          <div>
            <p className="text-sm text-zinc-500">
              Workspace / Overview
            </p>

            <h2 className="text-3xl font-bold mt-2">
              Dashboard
            </h2>

            <p className="text-zinc-400 mt-2">
              Your codebase intelligence workspace.
            </p>
          </div>

          <button
            onClick={handleSync}
            disabled={syncing}
            className="bg-violet-600 hover:bg-violet-500 disabled:opacity-50 px-5 py-3 rounded-lg font-medium transition"
          >
            {syncing ? "Syncing..." : "↻ Sync GitHub"}
          </button>
        </header>

        {/* Statistics */}
        <section className="grid grid-cols-1 sm:grid-cols-3 gap-5 mt-10">

          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
            <p className="text-zinc-400 text-sm">
              Connected Repositories
            </p>

            <h3 className="text-3xl font-bold mt-3">
              {repositories.length}
            </h3>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
            <p className="text-zinc-400 text-sm">
              Documentation Generated
            </p>

            <h3 className="text-3xl font-bold mt-3">0</h3>
          </div>

          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
            <p className="text-zinc-400 text-sm">
              AI Analysis
            </p>

            <h3 className="text-3xl font-bold mt-3">
              Coming Soon
            </h3>
          </div>

        </section>

        {/* Status messages */}
        {syncMessage && (
          <div className="mt-6 bg-green-500/10 border border-green-500/20 text-green-400 rounded-lg p-4">
            {syncMessage}
          </div>
        )}

        {error && (
          <div className="mt-6 bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg p-4">
            {error}
          </div>
        )}

{/* Repository File Explorer */}
{selectedRepo && (
  <section className="mt-10 bg-zinc-900 border border-zinc-800 rounded-xl p-6">

    <div className="flex flex-wrap justify-between items-center gap-4 mb-6">

      <div>
        <p className="text-sm text-zinc-500">
          Repository Explorer
        </p>

        <h3 className="text-xl font-semibold mt-1">
          {selectedRepo.full_name}
        </h3>

<button
  onClick={handleIndexRepository}
  disabled={indexing}
  className="bg-violet-600 hover:bg-violet-500 disabled:opacity-50 px-4 py-2 rounded-lg text-sm font-medium transition"
>
  {indexing ? "Indexing Repository..." : "Index Repository"}
</button>

<div className="flex items-center gap-3 mt-3">
  <label className="text-sm text-zinc-400">
    Branch:
  </label>

  <select
    value={selectedBranch}
    onChange={(e) => handleBranchChange(e.target.value)}
    disabled={branchLoading || branches.length === 0}
    className="rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-2 text-sm text-white outline-none focus:border-violet-500"
  >
    {branches.map((branch) => (
      <option key={branch.name} value={branch.name}>
        {branch.name}
      </option>
    ))}
  </select>
</div>
{/* Repository Indexing Results */}
{indexResult && (
  <div className="mt-4 bg-green-500/10 border border-green-500/20 rounded-lg p-4">
    <p className="text-green-400 font-medium">
      ✓ {indexResult.message}
    </p>

    <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-4">
      <div>
        <p className="text-xs text-zinc-400">Files Fetched</p>
        <p className="text-xl font-semibold">
          {indexResult.files_received}
        </p>
      </div>

      <div>
        <p className="text-xs text-zinc-400">Eligible Files</p>
        <p className="text-xl font-semibold">
          {indexResult.eligible_files}
        </p>
      </div>

      <div>
        <p className="text-xs text-zinc-400">Chunks Processed</p>
        <p className="text-xl font-semibold">
          {indexResult.chunks_processed}
        </p>
      </div>

      <div>
        <p className="text-xs text-zinc-400">Chunks Stored</p>
        <p className="text-xl font-semibold">
          {indexResult.chunks_stored}
        </p>
      </div>
    </div>

    <p className="text-xs text-zinc-500 mt-3">
      Branch: {indexResult.branch}
    </p>
  </div>
)}

{indexError && (
  <div className="mt-4 bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg p-4">
    {indexError}
  </div>
)}

      </div>

      <button
        onClick={() => {
          setSelectedRepo(null);
          setRepositoryTree(null);
          setSelectedFile(null);
          setTreeError("");
        }}
        className="text-sm text-violet-400 hover:text-violet-300"
      >
        ✕ Close Explorer
      </button>

    </div>
{/* Repository Q&A */}
<div className="mt-8 border-t border-zinc-800 pt-6">
  <h3 className="text-lg font-semibold text-white">
    Ask about this repository
  </h3>
  <p className="mt-1 text-sm text-zinc-400">
    Ask questions about the code, functions, architecture, or workflow.
  </p>

  <div className="mt-4 flex flex-col gap-3 sm:flex-row">
    <textarea
      value={question}
      onChange={(e) => setQuestion(e.target.value)}
      placeholder="e.g. How does the system generate and store embeddings?"
      rows={3}
      className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-4 py-3 text-sm text-white outline-none focus:border-violet-500"
    />

    <button
      onClick={handleAskQuestion}
      disabled={!question.trim() || qaLoading}
      className="rounded-lg bg-violet-600 px-5 py-3 text-sm font-medium text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
    >
      {qaLoading ? "Thinking..." : "Ask"}
    </button>
  </div>

  {qaError && (
    <p className="mt-3 text-sm text-red-400">{qaError}</p>
  )}

  {qaResponse && (
    <div className="mt-6 space-y-5">
      <div className="rounded-lg border border-zinc-800 bg-zinc-950 p-5">
        <h4 className="mb-3 font-semibold text-white">Answer</h4>
        <p className="whitespace-pre-wrap text-sm leading-7 text-zinc-300">
          {qaResponse.answer}
        </p>
      </div>

      {qaResponse.claims.length > 0 && (
        <div>
          <h4 className="mb-3 font-semibold text-white">
            Evidence and sources
          </h4>

          <div className="space-y-4">
            {qaResponse.claims.map((claim, index) => (
              <div
                key={index}
                className="rounded-lg border border-zinc-800 bg-zinc-950 p-4"
              >
                <p className="text-sm text-zinc-300">{claim.text}</p>

                <div className="mt-3 space-y-2">
                  {claim.sources.map((source) => {
                    const isExpanded = expandedSources.includes(
                      source.source_id
                    );

                    return (
                      <div
                        key={source.source_id}
                        className="rounded-md border border-zinc-800"
                      >
                        <button
                          onClick={() =>
                            setExpandedSources((previous) =>
                              isExpanded
                                ? previous.filter(
                                    (id) => id !== source.source_id
                                  )
                                : [...previous, source.source_id]
                            )
                          }
                          className="flex w-full items-center justify-between gap-3 px-3 py-2 text-left text-xs text-violet-300 hover:bg-zinc-900"
                        >
                          <span>
                            {source.file_path} : {source.start_line}–
                            {source.end_line}
                          </span>
                          <span>{isExpanded ? "−" : "+"}</span>
                        </button>

                        {isExpanded && (
                          <div className="border-t border-zinc-800 p-3">
                            <pre className="overflow-x-auto whitespace-pre-wrap text-xs leading-5 text-zinc-300">
                              <code>{source.content}</code>
                            </pre>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <p className="text-xs text-zinc-500">
        Retrieved {qaResponse.retrieved_chunks} chunks
        {" · "}
        {qaResponse.evidence_found
          ? "Supporting evidence found"
          : "No supporting evidence found"}
      </p>
    </div>
  )}
</div>
    {treeLoading && (
      <p className="text-zinc-400">
        Loading repository files...
      </p>
    )}

    {treeError && (
      <p className="text-red-400">
        {treeError}
      </p>
    )}

    {repositoryTree && (
      <>
        <div className="flex justify-between items-center mb-4">
          <p className="text-sm text-zinc-400">
            Files and folders
          </p>

          <p className="text-xs text-zinc-500">
            {repositoryTree.total_files} entries
          </p>
        </div>

        <div className="bg-[#09090b] border border-zinc-800 rounded-lg p-4 max-h-[500px] overflow-y-auto">
          {renderTree()}
        </div>

        {/* Source Code Viewer */}
{selectedFile && (
  <div className="mt-6 bg-[#09090b] border border-zinc-800 rounded-xl overflow-hidden">

    {/* File Header */}
    <div className="flex justify-between items-center px-5 py-4 border-b border-zinc-800">

      <div>
        <p className="text-sm font-medium text-violet-300">
          {selectedFile.split("/").pop()}
        </p>

        <p className="text-xs text-zinc-500 mt-1">
          {selectedFile}
        </p>
      </div>

      <span className="text-xs text-zinc-500">
        Source Code
      </span>

    </div>

    {/* Code Content */}
    <div className="p-5 max-h-[600px] overflow-auto">

      {fileLoading && (
        <p className="text-zinc-400">
          Fetching source code from GitHub...
        </p>
      )}

      {fileError && (
        <p className="text-red-400">
          {fileError}
        </p>
      )}

      {!fileLoading && !fileError && fileContent !== null && (
        <SyntaxHighlighter
  language={getLanguage(selectedFile)}
  style={oneDark}
  showLineNumbers
  wrapLongLines
  customStyle={{
    margin: 0,
    padding: "20px",
    background: "transparent",
    fontSize: "13px",
    lineHeight: "1.7",
  }}
  lineNumberStyle={{
    minWidth: "3em",
    paddingRight: "1em",
    color: "#71717a",
    borderRight: "1px solid #27272a",
    marginRight: "1em",
  }}
>
  {fileContent}
</SyntaxHighlighter>
      )}

    </div>

  </div>
)}

        {repositoryTree.truncated && (
          <p className="text-xs text-amber-400 mt-3">
            GitHub returned a truncated file tree.
          </p>
        )}
      </>
    )
      }
  
{/* Commit History */}
<div className="mt-8 border-t border-zinc-800 pt-6">

  <div className="flex justify-between items-center mb-4">
    <h3 className="text-lg font-semibold text-white">
      Commit History
    </h3>

    <span className="text-xs text-zinc-500">
      Latest 20 commits
    </span>
  </div>

  {commitLoading && (
    <p className="text-sm text-zinc-400">
      Loading commits...
    </p>
  )}

  {commitError && (
    <p className="text-sm text-red-400">
      {commitError}
    </p>
  )}

  {!commitLoading && !commitError && commits.length === 0 && (
    <p className="text-sm text-zinc-500">
      No commits found.
    </p>
  )}

  <div className="space-y-3">
    {commits.map((commit) => (
      <div
        key={commit.sha}
        className="bg-zinc-950 border border-zinc-800 rounded-lg p-4"
      >
        <a
          href={commit.html_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm font-medium text-violet-400 hover:text-violet-300"
        >
          {commit.message.split("\n")[0]}
        </a>

        <div className="flex flex-wrap gap-3 mt-2 text-xs text-zinc-500">
          <span>{commit.author}</span>

          <span>
            {commit.date
              ? new Date(commit.date).toLocaleString()
              : "Date unavailable"}
          </span>

          <span>{commit.sha.slice(0, 7)}</span>
        </div>
      </div>
    ))}
  </div>

</div>
{/* Pull Requests */}
<div className="mt-8 border-t border-zinc-800 pt-6">
  <div className="flex justify-between items-center mb-4">
    <h3 className="text-lg font-semibold text-white">
      Pull Requests
    </h3>
    <span className="text-xs text-zinc-500">
      Latest 20 pull requests
    </span>
  </div>

  {prLoading && (
    <p className="text-sm text-zinc-400">Loading pull requests...</p>
  )}

  {prError && (
    <p className="text-sm text-red-400">{prError}</p>
  )}

  {!prLoading && !prError && pullRequests.length === 0 && (
    <p className="text-sm text-zinc-500">No pull requests found.</p>
  )}

  <div className="space-y-3">
    {pullRequests.map((pr) => (
      <div
        key={pr.number}
        className="bg-zinc-950 border border-zinc-800 rounded-lg p-4"
      >
        <div className="flex justify-between gap-3">
          <a
            href={pr.html_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-violet-400 hover:text-violet-300"
          >
            #{pr.number} {pr.title}
          </a>

          <span className={`text-xs ${
            pr.state === "open" ? "text-green-400" : "text-zinc-400"
          }`}>
            {pr.state}
          </span>
        </div>

        <div className="flex flex-wrap gap-3 mt-2 text-xs text-zinc-500">
          <span>By {pr.user}</span>
          <span>{new Date(pr.created_at).toLocaleDateString()}</span>
          <span>{pr.head_branch} → {pr.base_branch}</span>
        </div>
      </div>
    ))}
  </div>
</div>
{/* Issues */}
<div className="mt-8 border-t border-zinc-800 pt-6">
  <div className="flex justify-between items-center mb-4">
    <h3 className="text-lg font-semibold text-white">
      Issues
    </h3>
    <span className="text-xs text-zinc-500">
      Latest 20 issues
    </span>
  </div>

  {issueLoading && (
    <p className="text-sm text-zinc-400">Loading issues...</p>
  )}

  {issueError && (
    <p className="text-sm text-red-400">{issueError}</p>
  )}

  {!issueLoading && !issueError && issues.length === 0 && (
    <p className="text-sm text-zinc-500">No issues found.</p>
  )}

  <div className="space-y-3">
    {issues.map((issue) => (
      <div
        key={issue.number}
        className="bg-zinc-950 border border-zinc-800 rounded-lg p-4"
      >
        <div className="flex justify-between gap-3">
          <a
            href={issue.html_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-violet-400 hover:text-violet-300"
          >
            #{issue.number} {issue.title}
          </a>

          <span className={`text-xs ${
            issue.state === "open" ? "text-green-400" : "text-zinc-400"
          }`}>
            {issue.state}
          </span>
        </div>

        <div className="flex flex-wrap gap-3 mt-2 text-xs text-zinc-500">
          <span>By {issue.user}</span>
          <span>{new Date(issue.created_at).toLocaleDateString()}</span>
          <span>{issue.comments} comments</span>
        </div>

        {issue.labels.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3">
            {issue.labels.map((label) => (
              <span
                key={label}
                className="rounded-full border border-zinc-700 px-2 py-1 text-xs text-zinc-400"
              >
                {label}
              </span>
            ))}
          </div>
        )}
      </div>
    ))}
  </div>
</div>
  </section>
)}
        {/* Repository List */}
        <section id="repositories" className="mt-12">
          

          <div className="flex justify-between items-center mb-6">

            <div>
              <h3 className="text-xl font-semibold">
                Your Repositories
              </h3>

              <p className="text-sm text-zinc-500 mt-1">
                Repositories connected through your GitHub App.
              </p>
            </div>

            <button
              onClick={fetchRepositories}
              disabled={loading}
              className="text-sm text-violet-400 hover:text-violet-300 disabled:opacity-50"
            >
              ↻ Refresh
            </button>

          </div>

          {loading && (
            <p className="text-zinc-400">
              Loading repositories...
            </p>
          )}

          {!loading && repositories.length === 0 && !error && (
            <div className="border border-dashed border-zinc-700 rounded-xl p-12 text-center">

              <h4 className="text-lg font-semibold">
                No repositories yet
              </h4>

              <p className="text-zinc-400 mt-2">
                Click Sync GitHub to import your repositories.
              </p>

            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">

            {repositories.map((repo) => (

              <div
                key={repo.id}
                onClick={() => handleOpenRepository(repo)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  handleOpenRepository(repo);
                }
                }}
              className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 hover:border-violet-500/50 transition cursor-pointer"
              >

                <div className="flex justify-between items-start gap-3">

                  <div>
                    <h4 className="text-lg font-semibold">
                      {repo.name}
                    </h4>

                    <p className="text-sm text-zinc-500 mt-1">
                      {repo.full_name}
                    </p>
                  </div>

                  <span
                    className={`text-xs px-3 py-1 rounded-full ${
                      repo.is_private
                        ? "bg-amber-500/10 text-amber-400"
                        : "bg-green-500/10 text-green-400"
                    }`}
                  >
                    {repo.is_private ? "Private" : "Public"}
                  </span>

                </div>

                <p className="text-sm text-zinc-400 mt-5 min-h-10">
                  {repo.description || "No description available."}
                </p>

                <div className="flex flex-wrap justify-between items-center gap-3 mt-6">

                  <div className="flex flex-wrap gap-3 text-sm">
                    <span className="text-violet-300">
                      {repo.primary_language || "Language not specified"}
                    </span>

                    {repo.default_branch && (
                      <span className="text-zinc-500">
                        Branch: {repo.default_branch}
                      </span>
                    )}
                  </div>

                  <a
                    href={repo.github_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm text-zinc-400 hover:text-white"
                  >
                    View GitHub ↗
                  </a>

                </div>

              </div>

            ))}

          </div>

        </section>

      </main>
    </div>
  );
}
