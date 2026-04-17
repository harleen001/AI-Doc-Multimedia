import { useState } from "react";
import { useLocation } from "wouter";
import { useAuth } from "@/lib/auth-context";
import { api } from "@/lib/api";
import { useToast } from "@/hooks/use-toast";

export default function AuthPage() {
  const { login } = useAuth();
  const [, navigate] = useLocation();
  const { toast } = useToast();
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState<"signin" | "signup">("signin");

  const [loginForm, setLoginForm] = useState({ email: "", password: "" });
  const [registerForm, setRegisterForm] = useState({ username: "", email: "", password: "" });

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.auth.login(loginForm);
      login(res.token, res.user);
      navigate("/");
    } catch (err: any) {
      toast({ title: "Sign in failed", description: err.message, variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.auth.register(registerForm);
      login(res.token, res.user);
      navigate("/");
    } catch (err: any) {
      toast({ title: "Sign up failed", description: err.message, variant: "destructive" });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex overflow-hidden" style={{ background: "#08080f" }}>
      {/* Ambient glow blobs */}
      <div
        aria-hidden
        style={{
          position: "fixed", top: "-20%", left: "-10%",
          width: "55vw", height: "55vw",
          background: "radial-gradient(circle, rgba(124,58,237,0.18) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        aria-hidden
        style={{
          position: "fixed", bottom: "-15%", right: "-5%",
          width: "45vw", height: "45vw",
          background: "radial-gradient(circle, rgba(34,211,238,0.12) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Left editorial panel */}
      <div className="hidden lg:flex flex-col justify-between flex-1 p-14 relative z-10">
        {/* Logo mark */}
        <div className="flex items-center gap-2.5">
          <div style={{
            width: 32, height: 32, borderRadius: 8,
            background: "linear-gradient(135deg, #7c3aed, #22d3ee)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M2 4h12M2 8h8M2 12h10" stroke="white" strokeWidth="1.5" strokeLinecap="round"/>
            </svg>
          </div>
          <span style={{ color: "rgba(255,255,255,0.9)", fontWeight: 600, fontSize: 15, letterSpacing: "0.01em" }}>
            Querify AI
          </span>
        </div>

        {/* Main headline */}
        <div style={{ maxWidth: 540 }}>
          <div style={{
            display: "inline-flex", alignItems: "center", gap: 8,
            background: "rgba(124,58,237,0.15)",
            border: "1px solid rgba(124,58,237,0.3)",
            borderRadius: 100, padding: "4px 14px", marginBottom: 28,
          }}>
            <div style={{ width: 6, height: 6, borderRadius: "50%", background: "#a78bfa" }} />
            <span style={{ color: "#a78bfa", fontSize: 12, fontWeight: 500, letterSpacing: "0.06em" }}>
              POWERED BY GROQ · LLAMA 3.3 70B
            </span>
          </div>

          <h1 style={{
            color: "white",
            fontSize: "clamp(40px, 5vw, 68px)",
            fontWeight: 800,
            lineHeight: 1.05,
            letterSpacing: "-0.03em",
            marginBottom: 24,
          }}>
            Ask anything.<br />
            <span style={{
              background: "linear-gradient(90deg, #7c3aed, #22d3ee)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}>
              Get the truth.
            </span>
          </h1>

          <p style={{ color: "rgba(255,255,255,0.45)", fontSize: 17, lineHeight: 1.65, maxWidth: 420 }}>
            Upload documents, audio, and video. Our AI finds the exact answer — with source citations and timestamp playback.
          </p>

          {/* Feature tags */}
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginTop: 40 }}>
            {[
              { label: "PDF Semantic Search", color: "#7c3aed" },
              { label: "Whisper Transcription", color: "#0891b2" },
              { label: "Timestamp Playback", color: "#059669" },
              { label: "RAG + FAISS", color: "#d97706" },
            ].map(({ label, color }) => (
              <div key={label} style={{
                display: "flex", alignItems: "center", gap: 8,
                background: "rgba(255,255,255,0.04)",
                border: "1px solid rgba(255,255,255,0.08)",
                borderRadius: 8, padding: "8px 14px",
              }}>
                <div style={{ width: 7, height: 7, borderRadius: "50%", background: color, flexShrink: 0 }} />
                <span style={{ color: "rgba(255,255,255,0.6)", fontSize: 13, fontWeight: 500, fontFamily: "monospace" }}>
                  {label}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Bottom quote */}
        <p style={{ color: "rgba(255,255,255,0.2)", fontSize: 13 }}>
          "The fastest path from question to understanding."
        </p>
      </div>

      {/* Right form panel */}
      <div className="flex items-center justify-center w-full lg:w-auto lg:min-w-[480px] p-6 lg:p-14 relative z-10">
        <div style={{
          width: "100%", maxWidth: 400,
          background: "rgba(255,255,255,0.035)",
          backdropFilter: "blur(24px)",
          border: "1px solid rgba(255,255,255,0.07)",
          borderRadius: 20, padding: "40px 36px",
        }}>
          {/* Mode toggle */}
          <div style={{
            display: "flex",
            background: "rgba(255,255,255,0.05)",
            borderRadius: 10, padding: 4, marginBottom: 32,
          }}>
            {(["signin", "signup"] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                style={{
                  flex: 1, padding: "9px 0",
                  borderRadius: 8, border: "none", cursor: "pointer",
                  fontSize: 14, fontWeight: 500,
                  transition: "all 0.2s",
                  background: mode === m ? "rgba(124,58,237,0.7)" : "transparent",
                  color: mode === m ? "white" : "rgba(255,255,255,0.4)",
                  boxShadow: mode === m ? "0 2px 12px rgba(124,58,237,0.4)" : "none",
                }}
              >
                {m === "signin" ? "Sign In" : "Create Account"}
              </button>
            ))}
          </div>

          <h2 style={{
            color: "white", fontSize: 22, fontWeight: 700,
            letterSpacing: "-0.02em", marginBottom: 6,
          }}>
            {mode === "signin" ? "Welcome back" : "Get started free"}
          </h2>
          <p style={{ color: "rgba(255,255,255,0.35)", fontSize: 14, marginBottom: 28 }}>
            {mode === "signin" ? "Enter your credentials to continue." : "Create your account in seconds."}
          </p>

          {mode === "signin" ? (
            <form onSubmit={handleLogin} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <Field label="Email" type="email" placeholder="you@example.com"
                value={loginForm.email}
                onChange={(v) => setLoginForm({ ...loginForm, email: v })} required />
              <Field label="Password" type="password" placeholder="••••••••"
                value={loginForm.password}
                onChange={(v) => setLoginForm({ ...loginForm, password: v })} required />
              <SubmitButton loading={loading} label="Sign In" />
            </form>
          ) : (
            <form onSubmit={handleRegister} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <Field label="Username" type="text" placeholder="johndoe"
                value={registerForm.username}
                onChange={(v) => setRegisterForm({ ...registerForm, username: v })} required minLength={3} />
              <Field label="Email" type="email" placeholder="you@example.com"
                value={registerForm.email}
                onChange={(v) => setRegisterForm({ ...registerForm, email: v })} required />
              <Field label="Password" type="password" placeholder="Min 8 characters"
                value={registerForm.password}
                onChange={(v) => setRegisterForm({ ...registerForm, password: v })} required minLength={8} />
              <SubmitButton loading={loading} label="Create Account" />
            </form>
          )}

          <p style={{ color: "rgba(255,255,255,0.2)", fontSize: 12, textAlign: "center", marginTop: 24 }}>
            By continuing you agree to our Terms of Service.
          </p>
        </div>
      </div>
    </div>
  );
}

function Field({
  label, type, placeholder, value, onChange, required, minLength,
}: {
  label: string; type: string; placeholder: string;
  value: string; onChange: (v: string) => void;
  required?: boolean; minLength?: number;
}) {
  const [focused, setFocused] = useState(false);
  return (
    <div>
      <label style={{ display: "block", color: "rgba(255,255,255,0.5)", fontSize: 12,
        fontWeight: 500, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 8 }}>
        {label}
      </label>
      <input
        type={type}
        placeholder={placeholder}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        required={required}
        minLength={minLength}
        style={{
          width: "100%", boxSizing: "border-box",
          background: "rgba(255,255,255,0.06)",
          border: `1px solid ${focused ? "rgba(124,58,237,0.7)" : "rgba(255,255,255,0.09)"}`,
          borderRadius: 10, padding: "12px 14px",
          color: "white", fontSize: 14, outline: "none",
          boxShadow: focused ? "0 0 0 3px rgba(124,58,237,0.15)" : "none",
          transition: "border-color 0.15s, box-shadow 0.15s",
        }}
      />
    </div>
  );
}

function SubmitButton({ loading, label }: { loading: boolean; label: string }) {
  return (
    <button
      type="submit"
      disabled={loading}
      style={{
        width: "100%", padding: "13px 0", marginTop: 4,
        background: loading
          ? "rgba(124,58,237,0.4)"
          : "linear-gradient(90deg, #7c3aed 0%, #0e9ab8 100%)",
        border: "none", borderRadius: 10,
        color: "white", fontSize: 15, fontWeight: 600,
        cursor: loading ? "not-allowed" : "pointer",
        letterSpacing: "-0.01em",
        boxShadow: loading ? "none" : "0 4px 24px rgba(124,58,237,0.35)",
        transition: "opacity 0.2s, box-shadow 0.2s",
      }}
    >
      {loading ? "Loading…" : label}
    </button>
  );
}
