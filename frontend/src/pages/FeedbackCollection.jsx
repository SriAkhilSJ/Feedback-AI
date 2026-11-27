import React, { useState } from 'react';
import { Send, Star, CheckCircle2, Sparkles, Building, Tag } from 'lucide-react';
import { useWorkspace } from '../context/WorkspaceContext';
import { feedbackApi } from '../services/api';

export default function FeedbackCollection() {
  const { currentWorkspace } = useWorkspace();
  const [text, setText] = useState('');
  const [rating, setRating] = useState(5);
  const [category, setCategory] = useState('Product Quality');
  const [department, setDepartment] = useState('');
  const [isAnonymous, setIsAnonymous] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submittedResult, setSubmittedResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setSubmitting(true);
    try {
      const res = await feedbackApi.submit({
        workspace_id: currentWorkspace.id,
        text,
        rating,
        category,
        department,
        is_anonymous: isAnonymous,
        source_type: 'direct'
      });
      setSubmittedResult(res.data);
      setText('');
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center pb-2">
        <h1 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">
          Direct Feedback Collection
        </h1>
        <p className="text-xs text-slate-500">
          Submit feedback directly into the AI pipeline for instant sentiment analysis and topic extraction
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 shadow-sm">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
              Your Feedback or Review *
            </label>
            <textarea
              required
              rows={4}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="e.g. The Wi-Fi speed in the library has become very erratic during morning peak hours..."
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl p-3 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-brand-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                Category
              </label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-xl px-3 py-2 text-xs focus:outline-none focus:border-brand-500"
              >
                <option value="Infrastructure">Infrastructure</option>
                <option value="Product Quality">Product Quality</option>
                <option value="Customer Service">Customer Service</option>
                <option value="Teaching">Teaching & Faculty</option>
                <option value="Food and Canteen">Food & Canteen</option>
                <option value="Technical Issues">Technical Issues</option>
                <option value="Other">Other</option>
              </select>
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1">
                Rating (1 to 5)
              </label>
              <div className="flex items-center gap-1 pt-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setRating(star)}
                    className="focus:outline-none"
                  >
                    <Star
                      className={`w-6 h-6 ${
                        star <= rating
                          ? 'fill-amber-400 text-amber-400'
                          : 'text-slate-300 dark:text-slate-700'
                      }`}
                    />
                  </button>
                ))}
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white hover:opacity-95 shadow-glow transition-all flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span>{submitting ? 'Analyzing & Storing...' : 'Submit to AI Engine'}</span>
          </button>
        </form>

        {submittedResult && (
          <div className="mt-6 p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs">
            <div className="flex items-center gap-2 font-bold text-emerald-800 dark:text-emerald-300 mb-1">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              <span>Feedback Analysed & Saved to Supabase</span>
            </div>
            <p className="text-slate-600 dark:text-slate-300">
              Sentiment: <strong className="capitalize">{submittedResult.sentiment}</strong> (Score: {submittedResult.sentiment_score}) | Priority: <strong className="capitalize">{submittedResult.priority}</strong>
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
