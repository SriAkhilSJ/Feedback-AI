import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Building2, Lock, Mail, ShieldAlert, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useWorkspace } from '../context/WorkspaceContext';
import { workspaceApi } from '../services/api';

const ERROR_MESSAGE_ALIASES = {
  email: ['invalid email', 'email not confirmed', 'unable to validate email'],
  password: ['invalid login credentials', 'password'],
};

function fieldForMessage(message) {
  const lowered = (message || '').toLowerCase();
  const match = Object.entries(ERROR_MESSAGE_ALIASES).find(([, aliases]) =>
    aliases.some((alias) => lowered.includes(alias)),
  );
  return match ? match[0] : null;
}

export default function SignIn() {
  const { login } = useAuth();
  const { createWorkspace } = useWorkspace();
  const navigate = useNavigate();

  const [step, setStep] = useState('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [businessName, setBusinessName] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSignIn = async (event) => {
    event.preventDefault();
    setFieldErrors({});
    setFormError('');

    const errors = {};
    if (!email.trim()) errors.email = 'Enter the email address you signed up with.';
    if (!password) errors.password = 'Enter your password.';
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors);
      return;
    }

    setLoading(true);
    try {
      const result = await login(email.trim(), password);
      // Carry the token immediately: the interceptor reads it from storage, and
      // the auth listener may not have written it yet.
      const token = result?.session?.access_token;
      if (token) {
        localStorage.setItem('supabase_auth_token', token);
      }

      const response = await workspaceApi.list();
      if (Array.isArray(response.data) && response.data.length > 0) {
        navigate('/dashboard');
      } else {
        setStep('workspace');
      }
    } catch (err) {
      const message = err.response?.data?.detail?.message || err.message || 'Sign-in failed.';
      const field = err.response?.data?.detail?.field || fieldForMessage(message);
      if (field) {
        setFieldErrors({ [field]: message });
      } else {
        setFormError(message);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleCreateWorkspace = async (event) => {
    event.preventDefault();
    setFieldErrors({});
    setFormError('');

    if (!businessName.trim()) {
      setFieldErrors({ name: 'Name the business this feedback belongs to.' });
      return;
    }

    setLoading(true);
    try {
      await createWorkspace(businessName.trim());
      navigate('/dashboard');
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (detail?.field) {
        setFieldErrors({ [detail.field]: detail.message });
      } else {
        setFormError(detail?.message || 'The workspace could not be created.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-center items-center p-6 text-slate-100">
      <div className="w-full max-w-md bg-slate-900/90 border border-slate-800 rounded-2xl p-8 shadow-2xl backdrop-blur-xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 flex items-center justify-center text-white shadow-glow">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-white tracking-tight">
              {step === 'signin' ? 'Sign In' : 'Name Your Business'}
            </h2>
            <p className="text-xs text-slate-400">AI Feedback Intelligence Platform</p>
          </div>
        </div>

        {formError && (
          <div className="mb-4 p-3 rounded-lg bg-rose-950/50 border border-rose-800/60 text-rose-300 text-xs flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 shrink-0" />
            <span>{formError}</span>
          </div>
        )}

        {step === 'signin' ? (
          <form onSubmit={handleSignIn} className="space-y-4" noValidate>
            <div>
              <label htmlFor="signin-email" className="text-xs font-semibold text-slate-300 block mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <input
                  id="signin-email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="analyst@organization.com"
                  className={`w-full bg-slate-800/80 border rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none pl-9 ${
                    fieldErrors.email ? 'border-rose-500' : 'border-slate-700/80 focus:border-brand-500'
                  }`}
                />
                <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3 pointer-events-none" />
              </div>
              {fieldErrors.email && <p className="text-[11px] text-rose-400 mt-1">{fieldErrors.email}</p>}
            </div>

            <div>
              <label htmlFor="signin-password" className="text-xs font-semibold text-slate-300 block mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  id="signin-password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="••••••••"
                  className={`w-full bg-slate-800/80 border rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none pl-9 ${
                    fieldErrors.password ? 'border-rose-500' : 'border-slate-700/80 focus:border-brand-500'
                  }`}
                />
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3 pointer-events-none" />
              </div>
              {fieldErrors.password && <p className="text-[11px] text-rose-400 mt-1">{fieldErrors.password}</p>}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white hover:opacity-95 shadow-glow transition-all flex items-center justify-center gap-2 mt-2 disabled:opacity-50"
            >
              <span>{loading ? 'Authenticating...' : 'Sign In to Workspace'}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </form>
        ) : (
          <form onSubmit={handleCreateWorkspace} className="space-y-4" noValidate>
            <p className="text-xs text-slate-400">
              This account has no workspace yet. A workspace is the boundary its feedback, themes
              and reports live inside.
            </p>
            <div>
              <label htmlFor="business-name" className="text-xs font-semibold text-slate-300 block mb-1.5">
                Business Name
              </label>
              <div className="relative">
                <input
                  id="business-name"
                  type="text"
                  value={businessName}
                  onChange={(event) => setBusinessName(event.target.value)}
                  placeholder="e.g. ABC College or Apex Business"
                  className={`w-full bg-slate-800/80 border rounded-xl px-3.5 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none pl-9 ${
                    fieldErrors.name ? 'border-rose-500' : 'border-slate-700/80 focus:border-brand-500'
                  }`}
                />
                <Building2 className="w-4 h-4 text-slate-400 absolute left-3 top-3 pointer-events-none" />
              </div>
              {fieldErrors.name && <p className="text-[11px] text-rose-400 mt-1">{fieldErrors.name}</p>}
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-brand-600 to-indigo-600 text-white hover:opacity-95 shadow-glow transition-all flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <span>{loading ? 'Creating...' : 'Create Workspace'}</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
