import React, { useState } from 'react';
import { Send, Bot, User, Sparkles, Database, Layers, CheckCircle } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { chatbotApi } from '../services/api';

export default function Chatbot() {
  const { currentWorkspace } = useWorkspace();
  const [messages, setMessages] = useState([
    {
      sender: 'assistant',
      content: `Hello! I am your Feedback Intelligence Assistant. I am grounded directly in ${currentWorkspace.name}'s historical feedback records and issue tracking data. Ask me anything about sentiment patterns, repeated complaints, or cross-month improvements!`,
      sources: []
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const suggestedQueries = [
    'What are the most common complaints in September vs November?',
    'Which category has the highest negative sentiment?',
    'What is the status of critical infrastructure issues?',
    'Summarize top actionable recommendations.'
  ];

  const handleSend = async (textToSend) => {
    const text = textToSend || input;
    if (!text.trim()) return;

    const userMsg = { sender: 'user', content: text };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await chatbotApi.query({
        workspace_id: currentWorkspace.id,
        message: text
      });
      const aiReply = {
        sender: 'assistant',
        content: res.data.reply,
        sources: res.data.sources_cited || []
      };
      setMessages((prev) => [...prev, aiReply]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          sender: 'assistant',
          content: 'Unable to process query. Please ensure backend service is running and accessible.',
          sources: []
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="h-[calc(100vh-140px)] flex flex-col bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="h-14 px-6 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50/50 dark:bg-slate-950/40">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-brand-600 to-indigo-500 text-white flex items-center justify-center">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-xs font-bold text-slate-900 dark:text-white">Feedback Intelligence Assistant</h2>
            <p className="text-[10px] text-emerald-500 font-medium">Grounded RAG Engine Active</p>
          </div>
        </div>
        <div className="text-[11px] text-slate-400">
          Source: <span className="font-semibold text-slate-700 dark:text-slate-300">{currentWorkspace.name}</span>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex gap-3 max-w-2xl ${msg.sender === 'user' ? 'ml-auto flex-row-reverse' : ''}`}
          >
            <div
              className={`w-7 h-7 rounded-lg shrink-0 flex items-center justify-center text-xs font-bold ${
                msg.sender === 'user'
                  ? 'bg-slate-800 text-white'
                  : 'bg-brand-600 text-white shadow-glow'
              }`}
            >
              {msg.sender === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            <div
              className={`p-3.5 rounded-2xl text-xs leading-relaxed ${
                msg.sender === 'user'
                  ? 'bg-brand-600 text-white rounded-tr-none'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 rounded-tl-none border border-slate-200/60 dark:border-slate-700/60'
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content}</p>
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-400 italic">
            <Sparkles className="w-3.5 h-3.5 animate-spin text-brand-500" />
            <span>Consulting historical feedback records & calculating metrics...</span>
          </div>
        )}
      </div>

      {/* Suggested Queries */}
      <div className="px-6 py-2 border-t border-slate-100 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-950/20 flex flex-wrap gap-2">
        {suggestedQueries.map((query, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(query)}
            className="text-[11px] text-slate-600 dark:text-slate-400 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-full px-3 py-1 hover:border-brand-500 hover:text-brand-600 transition-colors"
          >
            {query}
          </button>
        ))}
      </div>

      {/* Input Field */}
      <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about recurring complaints, satisfaction trends, or recommendations..."
            className="flex-1 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-brand-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-4 py-2.5 rounded-xl bg-brand-600 text-white text-xs font-semibold hover:bg-brand-700 transition-all disabled:opacity-40"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
