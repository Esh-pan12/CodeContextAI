
"use client";

import { useEffect, useState } from "react";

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

const API_URL = "http://127.0.0.1:8000";

export default function Home() {
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState("");
  const [syncMessage, setSyncMessage] = useState("");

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

  useEffect(() => {
    fetchRepositories();
  }, []);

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
                className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 hover:border-violet-500/50 transition"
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
