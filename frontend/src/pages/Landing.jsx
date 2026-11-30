import React, { lazy, Suspense } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Sparkles,
  Shield,
  BarChart3,
  Bot,
  Layers,
  CheckCircle2,
  UploadCloud,
  Globe2,
  TrendingUp,
  Lightbulb,
  FileSpreadsheet,
  Cpu,
  ChevronRight,
  Database,
  Building2,
  ArrowUpRight
} from 'lucide-react';
const Canvas3D = lazy(() => import('../components/Canvas3D'));

export default function Landing() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col selection:bg-brand-500 selection:text-white overflow-x-hidden">
      {/* Glow Backdrops */}
      <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 mx-auto h-[400px] w-full max-w-[800px] rounded-full bg-brand-600/15 blur-[120px]" />
      <div className="pointer-events-none absolute right-0 top-[600px] -z-10 h-[400px] w-full max-w-[500px] rounded-full bg-indigo-600/10 blur-[140px]" />

      {/* Navigation Bar */}
      <nav className="sticky top-0 z-50 flex h-20 min-w-0 items-center justify-between gap-2 border-b border-slate-800/80 bg-slate-950/70 px-4 backdrop-blur-md sm:px-6 lg:px-16">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center text-white shadow-glow">
            <Sparkles className="w-5 h-5" />
          </div>
          <div className="hidden min-w-0 sm:block">
            <span className="block truncate text-base font-bold tracking-tight text-white">AI Feedback Intelligence</span>
            <span className="block text-[10px] font-semibold tracking-wider text-brand-400">FEEDBACK AI</span>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-8 text-xs font-semibold text-slate-400">
          <a href="#how-it-works" className="hover:text-white transition-colors">How It Works</a>
          <a href="#features" className="hover:text-white transition-colors">Platform Features</a>
        </div>

        <div className="flex shrink-0 items-center gap-2 sm:gap-4">
          <Link
            to="/signin"
            className="hidden px-3 py-2 text-xs font-semibold text-slate-300 transition-colors hover:text-white sm:block"
          >
            Sign In
          </Link>
          <Link
            to="/dashboard"
            className="text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 hover:from-brand-500 hover:to-indigo-500 text-white px-4 py-2.5 rounded-xl shadow-glow transition-all flex items-center gap-1.5"
          >
            <span>Launch Platform</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </nav>

      {/* Hero Section with 3D AI Visual */}
      <section className="relative mx-auto flex w-full min-w-0 max-w-7xl flex-col items-center justify-between gap-12 px-6 pb-20 pt-16 lg:flex-row lg:px-16">
        <div className="w-full min-w-0 space-y-6 text-left lg:w-1/2">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-950/80 border border-brand-800/60 text-brand-300 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5 text-brand-400 animate-pulse" />
            <span>Customer feedback intelligence, end to end</span>
          </div>

          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.15]">
            Turn Every Feedback into <br />
            <span className="bg-gradient-to-r from-brand-400 via-indigo-300 to-purple-400 bg-clip-text text-transparent">
              Intelligent Decisions.
            </span>
          </h1>

          <p className="text-base text-slate-400 max-w-xl leading-relaxed">
            Turn a folder of customer feedback into themes, sentiment-derived figures, ranked complaints and six sections you can hand to a client. One workspace, one run, one report.
          </p>

          <div className="flex flex-wrap items-center gap-4 pt-2">
            <Link
              to="/dashboard"
              className="px-6 py-3.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white hover:opacity-95 shadow-glow transition-all flex items-center gap-2"
            >
              <span>Explore Live Dashboard</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <a
              href="#how-it-works"
              className="px-6 py-3.5 rounded-xl text-xs font-semibold bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-all flex items-center gap-2"
            >
              <span>Explore Features</span>
              <ChevronRight className="w-3.5 h-3.5 text-slate-500" />
            </a>
          </div>

          {/* Social Proof / Capability Badges */}
          <div className="grid grid-cols-1 gap-3 border-t border-slate-800/80 pt-6 text-left sm:grid-cols-3 sm:gap-4">
            <div>
              <div className="text-xl font-bold text-white">Multi-Source</div>
              <div className="text-[11px] text-slate-500">A folder of CSV files</div>
            </div>
            <div>
              <div className="text-xl font-bold text-brand-400">pgvector RAG</div>
              <div className="text-[11px] text-slate-500">A six-section PDF report</div>
            </div>
            <div>
              <div className="text-xl font-bold text-emerald-400">Supabase DB</div>
              <div className="text-[11px] text-slate-500">Row Level Security</div>
            </div>
          </div>
        </div>

        {/* 3D Visual Container */}
        <div className="relative flex w-full min-w-0 items-center justify-center lg:w-1/2">
          <div className="w-full max-w-[500px] h-[440px] bg-gradient-to-b from-slate-900/60 to-slate-950/80 border border-slate-800/80 rounded-3xl p-4 shadow-2xl backdrop-blur-xl relative overflow-hidden flex flex-col">
            <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800 text-xs text-slate-400">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                <span>Neural Intelligence Visualizer</span>
              </div>
              <span className="text-[10px] font-mono text-brand-400">3D R3F Core</span>
            </div>
            <div className="flex-1 w-full h-full">
              <Suspense fallback={null}>
          <Canvas3D />
        </Suspense>
            </div>
            <div className="text-center text-[10px] text-slate-500 py-1 border-t border-slate-800">
              Interactive 3D AI Core • Drag to Rotate Neural Graph
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className="py-20 px-6 lg:px-16 max-w-7xl mx-auto border-t border-slate-800/80">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <span className="text-xs font-bold text-brand-400 uppercase tracking-wider">End-to-End Pipeline</span>
          <h2 className="text-3xl font-extrabold text-white mt-2">How AI Feedback Intelligence Works</h2>
          <p className="text-xs text-slate-400 mt-2">
            From a folder of exported feedback to the two questions a business asks: what did they love, and what went wrong.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 relative">
            <div className="w-10 h-10 rounded-xl bg-brand-950 border border-brand-800/60 text-brand-400 flex items-center justify-center font-bold text-sm mb-4">
              01
            </div>
            <h3 className="text-sm font-bold text-white mb-2">Ingest Feedback</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Choose a folder of CSV exports, or share a public feedback link that collects submissions directly into the same workspace.
            </p>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 relative">
            <div className="w-10 h-10 rounded-xl bg-indigo-950 border border-indigo-800/60 text-indigo-400 flex items-center justify-center font-bold text-sm mb-4">
              02
            </div>
            <h3 className="text-sm font-bold text-white mb-2">AI & NLP Engine</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Normalizes text, scores sentiment polarity (-1.0 to +1.0), detects domain categories, and extracts TF-IDF key phrases.
            </p>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 relative">
            <div className="w-10 h-10 rounded-xl bg-purple-950 border border-purple-800/60 text-purple-400 flex items-center justify-center font-bold text-sm mb-4">
              03
            </div>
            <h3 className="text-sm font-bold text-white mb-2">See both views at once</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Every run ranks what customers complained about, with mention counts and mean intensity, next to what they loved — neither side is hidden by the other.
            </p>
          </div>

          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 relative">
            <div className="w-10 h-10 rounded-xl bg-emerald-950 border border-emerald-800/60 text-emerald-400 flex items-center justify-center font-bold text-sm mb-4">
              04
            </div>
            <h3 className="text-sm font-bold text-white mb-2">Decide & Monitor</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Review grounded AI recommendations, query the RAG assistant with real DB citations, and verify that complaints drop over time.
            </p>
          </div>
        </div>
      </section>

      {/* Platform Features Grid */}
      <section id="features" className="py-20 px-6 lg:px-16 max-w-7xl mx-auto border-t border-slate-800/80">
        <div className="text-center max-w-2xl mx-auto mb-14">
          <span className="text-xs font-bold text-brand-400 uppercase tracking-wider">Enterprise Architecture</span>
          <h2 className="text-3xl font-extrabold text-white mt-2">Built for Modern Organizations</h2>
          <p className="text-xs text-slate-400 mt-2">
            Tailored for colleges, SaaS businesses, customer support teams, events, and HR departments.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <Building2 className="w-6 h-6 text-brand-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Multi-Workspace Isolation</h3>
            <p className="text-xs text-slate-400">
              Each workspace sees only its own records, themes and reports: every read is scoped to the signed-in session, and a member never sees another business.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <TrendingUp className="w-6 h-6 text-emerald-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Historical Cohort Comparison</h3>
            <p className="text-xs text-slate-400">
              Compare September vs October vs November data to prove that interventions resolved recurring complaints.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <Bot className="w-6 h-6 text-indigo-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Feedback Intelligence Assistant</h3>
            <p className="text-xs text-slate-400">
              Conversational RAG assistant grounded in actual database records. Calculates accurate statistics without LLM hallucination.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <Shield className="w-6 h-6 text-purple-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Sentiment-derived, and it says so</h3>
            <p className="text-xs text-slate-400">
              No black-box mystery. Severity is transparently computed based on complaint frequency, negative polarity intensity, and severity.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <Lightbulb className="w-6 h-6 text-amber-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Actionable AI Recommendations</h3>
            <p className="text-xs text-slate-400">
              Generates practical, high-impact suggestions grounded directly in verified feedback evidence with measurable expected impact.
            </p>
          </div>

          <div className="p-6 rounded-2xl bg-slate-900/50 border border-slate-800 hover:border-slate-700 transition-all">
            <Database className="w-6 h-6 text-sky-400 mb-3" />
            <h3 className="text-sm font-bold text-white mb-2">Enterprise Supabase & pgvector</h3>
            <p className="text-xs text-slate-400">
              PostgreSQL relational constraints, pgvector semantic embeddings, and ReportLab PDF/CSV generation for executive auditing.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-10 px-6 lg:px-16 mt-auto">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-brand-400" />
            <span className="font-semibold text-slate-300">AI Feedback Intelligence System</span>
          </div>
          <div>
            Built with React, Vite, Tailwind CSS, FastAPI, and Supabase PostgreSQL.
          </div>
        </div>
      </footer>
    </div>
  );
}
