import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Code2, Columns, Star, AlertCircle, Loader2 } from 'lucide-react';
import { MetaEquivLogo } from '../assets/MetaEquivLogo';
import Button from '../components/ui/Button';
import { useAuth } from '../hooks/useAuth';

export const SignIn = () => {
  const navigate = useNavigate();
  const { login, register, loginGuest } = useAuth();
  const [isRegisterMode, setIsRegisterMode] = useState(false);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim() || !password) return;
    setError('');
    setSubmitting(true);
    try {
      if (isRegisterMode) {
        if (!name.trim()) {
          setError('Please enter your full name.');
          setSubmitting(false);
          return;
        }
        await register({ name: name.trim(), email: email.trim(), password });
      } else {
        await login(email.trim(), password);
      }
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Authentication failed. Please check your credentials.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleGuest = async () => {
    setError('');
    setSubmitting(true);
    try {
      await loginGuest();
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Unable to start guest session.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-white text-slate-900 select-none">
      {/* LEFT COLUMN: Dark Navy Branding Panel */}
      <div className="md:w-1/2 lg:w-7/12 bg-[#121927] text-white p-8 sm:p-12 lg:p-16 flex flex-col justify-between relative overflow-hidden">
        <div className="absolute -right-24 -top-24 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <MetaEquivLogo light />
        </div>

        <div className="my-auto py-12 max-w-lg relative z-10">
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white leading-tight mb-5">
            Is your new metaheuristic actually new?
          </h1>

          <p className="text-sm text-slate-300 leading-relaxed mb-8">
            MetaEquiv reads the update equations of an iterative, nature-inspired optimiser,
            converts them to a canonical symbolic form, and checks them against a reference
            library of published algorithms.
          </p>

          <div className="space-y-3.5">
            <div className="flex items-start gap-3 text-xs sm:text-sm text-slate-200">
              <div className="p-1 rounded bg-blue-500/20 text-blue-400 shrink-0 mt-0.5">
                <Code2 className="w-4 h-4" />
              </div>
              <span>Symbolic parsing of position and velocity update rules</span>
            </div>

            <div className="flex items-start gap-3 text-xs sm:text-sm text-slate-200">
              <div className="p-1 rounded bg-blue-500/20 text-blue-400 shrink-0 mt-0.5">
                <Columns className="w-4 h-4" />
              </div>
              <span>Side-by-side structural and operator comparison</span>
            </div>

            <div className="flex items-start gap-3 text-xs sm:text-sm text-slate-200">
              <div className="p-1 rounded bg-blue-500/20 text-blue-400 shrink-0 mt-0.5">
                <Star className="w-4 h-4" />
              </div>
              <span>Novelty verdict with the reasoning that produced it</span>
            </div>
          </div>
        </div>

        <div className="relative z-10 pt-6 border-t border-[#1e293b] text-xs text-slate-400">
          Engineering Capstone Project · AI for Computational Intelligence
        </div>
      </div>

      {/* RIGHT COLUMN: Sign In / Register Form */}
      <div className="flex-1 flex flex-col justify-center items-center p-6 sm:p-12 lg:p-16 bg-white">
        <div className="w-full max-w-sm space-y-6">
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-slate-900">
              {isRegisterMode ? 'Create account' : 'Sign in'}
            </h2>
            <p className="text-xs text-slate-500 mt-1">
              {isRegisterMode
                ? 'Register an institutional account to persist your analyses.'
                : 'Use your institutional account to continue.'}
            </p>
          </div>

          {error && (
            <div className="flex items-start gap-2 p-3 rounded-md bg-rose-50 border border-rose-200 text-xs text-rose-800">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {isRegisterMode && (
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Full name
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Dr. A. Researcher"
                  className="w-full px-3.5 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-600 transition-colors shadow-2xs"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Institutional email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@university.edu"
                className="w-full px-3.5 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-600 transition-colors shadow-2xs"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-semibold text-slate-700">
                  Password
                </label>
                {!isRegisterMode && (
                  <button
                    type="button"
                    onClick={() => {
                      setIsRegisterMode(true);
                      setError('');
                    }}
                    className="text-xs text-blue-600 hover:text-blue-800"
                  >
                    Need an account?
                  </button>
                )}
              </div>
              <input
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3.5 py-2 text-xs sm:text-sm text-slate-800 bg-white border border-slate-300 rounded-md placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-600 transition-colors shadow-2xs"
              />
            </div>

            <Button
              type="submit"
              variant="primary"
              size="lg"
              disabled={submitting}
              className="w-full font-semibold flex items-center justify-center gap-2"
            >
              {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>{isRegisterMode ? 'Create account' : 'Sign in'}</span>
            </Button>

            {isRegisterMode && (
              <div className="text-center">
                <button
                  type="button"
                  onClick={() => {
                    setIsRegisterMode(false);
                    setError('');
                  }}
                  className="text-xs text-blue-600 hover:text-blue-800"
                >
                  Already have an account? Sign in
                </button>
              </div>
            )}
          </form>

          <div className="relative flex items-center justify-center my-4">
            <div className="border-t border-slate-200 w-full" />
            <span className="bg-white px-3 text-xs text-slate-400 absolute">or</span>
          </div>

          <div className="space-y-2.5">
            <Button
              type="button"
              variant="outline"
              size="lg"
              disabled={submitting}
              onClick={handleGuest}
              className="w-full text-slate-700 font-medium"
            >
              Continue as guest reviewer
            </Button>
            <p className="text-[11px] text-slate-400 leading-normal text-center">
              Guest sessions can run comparisons against the reference library without creating a user account.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SignIn;
