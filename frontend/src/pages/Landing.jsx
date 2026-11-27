import React from 'react';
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
import Canvas3D from '../components/Canvas3D';

export default function Landing() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col selection:bg-brand-500 selection:text-white overflow-x-hidden">
      {/* Glow Backdrops */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-brand-600/15 blur-[120px] rounded-full pointer-events-none -z-10" />
      <div className="absolute top-[600px] right-0 w-[500px] h-[400px] bg-indigo-600/10 blur-[140px] rounded-full pointer-events-none -z-10" />

      {/* Navigation Bar */}
      <nav className="h-20 border-b border-slate-800/80 px-6 lg:px-16 flex items-center justify-between backdrop-blur-md bg-slate-950/70 sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center text-white shadow-glow">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <span className="font-bold text-white text-base tracking-tight block">AI Feedback Intelligence</span>
            <span className="text-[10px] text-brand-400 font-semibold tracking-wider block">LUNETRON WEB SERVICES</span>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-8 text-xs font-semibold text-slate-400">
          <a href="#how-it-works" className="hover:text-white transition-colors">How It Works</a>
          <a href="#features" className="hover:text-white transition-colors">Platform Features</a>
          <a href="#integrations" className="hover:text-white transition-colors">Data Ingestion</a>
          <a href="#preview" className="hover:text-white transition-colors">Live Preview</a>
        </div>

        <div className="flex items-center gap-4">
          <Link
            to="/login"
            className="text-xs font-semibold text-slate-300 hover:text-white px-3 py-2 transition-colors"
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
      <section className="relative px-6 lg:px-16 pt-16 pb-20 max-w-7xl mx-auto flex flex-col lg:flex-row items-center justify-between gap-12">
        <div className="lg:w-1/2 space-y-6 text-left">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-950/80 border border-brand-800/60 text-brand-300 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5 text-brand-400 animate-pulse" />
            <span>Internship Project for Lunetron Web Services</span>
          </div>

          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-white leading-[1.15]">
            Turn Every Feedback into <br />
            <span className="bg-gradient-to-r from-brand-400 via-indigo-300 to-purple-400 bg-clip-text text-transparent">
              Intelligent Decisions.
            </span>
          </h1>

          <p className="text-base text-slate-400 max-w-xl leading-relaxed">
            An AI-powered feedback intelligence platform that transforms multi-channel customer, student, and employee feedback into meaningful insights, detects critical issues, and recommends smarter actions.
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
          <div className="pt-6 border-t border-slate-800/80 grid grid-cols-3 gap-4 text-left">
            <div>
              <div className="text-xl font-bold text-white">Multi-Source</div>
              <div className="text-[11px] text-slate-500">CSV, Excel, URLs, Webhooks</div>
            </div>
            <div>
              <div className="text-xl font-bold text-brand-400">pgvector RAG</div>
              <div className="text-[11px] text-slate-500">Grounded AI Chatbot</div>
            </div>
            <div>
              <div className="text-xl font-bold text-emerald-400">Supabase DB</div>
              <div className="text-[11px] text-slate-500">Row Level Security</div>
            </div>
          </div>
        </div>

        {/* 3D Visual Container */}
        <div className="lg:w-1/2 w-full flex items-center justify-center relative">
          <div className="w-full max-w-[500px] h-[440px] bg-gradient-to-b from-slate-900/60 to-slate-950/80 border border-slate-800/80 rounded-3xl p-4 shadow-2xl backdrop-blur-xl relative overflow-hidden flex flex-col">
            <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800 text-xs text-slate-400">
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                <span>Neural Intelligence Visualizer</span>
              </div>
              <span className="text-[10px] font-mono text-brand-400">3D R3F Core</span>
            </div>
            <div className="flex-1 w-full h-full">
              <Canvas3D />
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
            From raw, unstructured multi-channel text to clustered issues and validated improvements.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 relative">
            <div className="w-10 h-10 rounded-xl bg-brand-950 border border-brand-800/60 text-brand-400 flex items-center justify-center font-bold text-sm mb-4">
              01
            </div>
            <h3 className="text-sm font-bold text-white mb-2">Ingest Feedback</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Upload multiple CSV/Excel files (Sep, Oct, Nov cohorts), scrape public feedback URLs, or receive live webhook submissions.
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
            <h3 className="text-sm font-bold text-white mb-2">Cluster Repeated Issues</h3>
            <p className="text-xs text-slate-400 leading-relaxed">
              Groups semantically similar complaints into trackable issues and assigns transparent priority scores (Critical, High, Medium, Low).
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
              Each organization (e.g. ABC College, XYZ Business) maintains completely isolated datasets, issues, and AI conversations via Supabase RLS.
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
            <h3 className="text-sm font-bold text-white mb-2">Transparent Priority Algorithm</h3>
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
            <span>• Developed for Lunetron Web Services Internship</span>
          </div>
          <div>
            Built with React, Vite, Tailwind CSS, FastAPI, and Supabase PostgreSQL.
          </div>
        </div>
      </footer>
    </div>
  );
}
