function publicAsset(name: string): string {
  const base = import.meta.env.BASE_URL || '/';
  const root = base.endsWith('/') ? base : `${base}/`;
  return `${root}${name}`;
}

const PRIMARY = publicAsset('real404.jpg');

export default function NotFoundScreen({
  onAdminSignIn,
  onGoHome,
}: {
  onAdminSignIn?: () => void;
  onGoHome?: () => void;
}) {
  return (
    <div className="nf-shell">
      <div className="nf-bg" aria-hidden>
        <div className="nf-grid" />
        <div className="nf-orb nf-orb-a" />
        <div className="nf-orb nf-orb-b" />
        <div className="nf-orb nf-orb-c" />
        <div className="nf-scan" />
        <div className="nf-stars" />
        <div className="nf-ring nf-ring-a" />
        <div className="nf-ring nf-ring-b" />
      </div>

      <div className="nf-content">
        <div className="nf-badge">
          <span className="nf-badge-dot" />
          Error 404 · Page not found
        </div>

        <div className="nf-frame">
          <img
            src={PRIMARY}
            alt="404 — page not found"
            className="nf-art"
            onError={(e) => {
              const el = e.currentTarget;
              if (el.dataset.fallback) return;
              el.dataset.fallback = '1';
              el.style.display = 'none';
            }}
          />
        </div>

        <p className="nf-copy">This page doesn't exist — or the station got overrun.</p>

        <div className="nf-actions">
          {onGoHome ? (
            <button type="button" onClick={onGoHome} className="nf-home-btn">
              Back to login
            </button>
          ) : null}
          {onAdminSignIn ? (
            <button type="button" onClick={onAdminSignIn} className="nf-admin-btn">
              Admin sign in
            </button>
          ) : null}
        </div>
      </div>

      <style>{`
        .nf-shell {
          position: fixed;
          inset: 0;
          z-index: 50;
          overflow: hidden;
          color: #f5f3ff;
          background: #070414;
        }
        .nf-bg {
          position: absolute;
          inset: 0;
          pointer-events: none;
          background:
            radial-gradient(ellipse 80% 55% at 50% 110%, rgba(109, 40, 217, 0.45) 0%, transparent 60%),
            radial-gradient(ellipse 40% 35% at 12% 18%, rgba(56, 189, 248, 0.14) 0%, transparent 55%),
            radial-gradient(ellipse 36% 30% at 88% 12%, rgba(244, 114, 182, 0.12) 0%, transparent 55%),
            linear-gradient(180deg, #050210 0%, #12042c 48%, #080318 100%);
        }
        .nf-grid {
          position: absolute;
          inset: 0;
          opacity: 0.18;
          background-image:
            linear-gradient(rgba(167, 139, 250, 0.12) 1px, transparent 1px),
            linear-gradient(90deg, rgba(167, 139, 250, 0.12) 1px, transparent 1px);
          background-size: 48px 48px;
          mask-image: radial-gradient(ellipse 70% 60% at 50% 40%, #000 20%, transparent 75%);
        }
        .nf-orb {
          position: absolute;
          border-radius: 9999px;
          filter: blur(40px);
          opacity: 0.55;
        }
        .nf-orb-a { width: 280px; height: 280px; left: -60px; top: 10%; background: #7c3aed; }
        .nf-orb-b { width: 220px; height: 220px; right: -40px; top: 20%; background: #db2777; }
        .nf-orb-c { width: 180px; height: 180px; left: 40%; bottom: -40px; background: #2563eb; }
        .nf-scan {
          position: absolute;
          inset: 0;
          background: linear-gradient(180deg, transparent 0%, rgba(167,139,250,0.06) 50%, transparent 100%);
          background-size: 100% 220%;
          animation: nf-scan 7s linear infinite;
        }
        .nf-stars {
          position: absolute;
          inset: 0;
          background-image: radial-gradient(1px 1px at 20px 30px, rgba(255,255,255,0.5) 50%, transparent 50%),
            radial-gradient(1px 1px at 80px 120px, rgba(255,255,255,0.35) 50%, transparent 50%),
            radial-gradient(1px 1px at 160px 60px, rgba(255,255,255,0.4) 50%, transparent 50%),
            radial-gradient(1px 1px at 240px 180px, rgba(255,255,255,0.3) 50%, transparent 50%);
          background-size: 280px 220px;
          opacity: 0.5;
        }
        .nf-ring {
          position: absolute;
          left: 50%;
          top: 42%;
          border: 1px solid rgba(167, 139, 250, 0.2);
          border-radius: 9999px;
          transform: translate(-50%, -50%);
        }
        .nf-ring-a { width: min(70vw, 520px); height: min(70vw, 520px); }
        .nf-ring-b { width: min(50vw, 360px); height: min(50vw, 360px); opacity: 0.6; }
        .nf-content {
          position: relative;
          z-index: 1;
          min-height: 100%;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: 32px 20px 48px;
          text-align: center;
          gap: 16px;
        }
        .nf-badge {
          display: inline-flex;
          align-items: center;
          gap: 8px;
          padding: 6px 12px;
          border-radius: 9999px;
          font-size: 11px;
          letter-spacing: 0.08em;
          text-transform: uppercase;
          color: #ddd6fe;
          background: rgba(76, 29, 149, 0.45);
          border: 1px solid rgba(167, 139, 250, 0.35);
        }
        .nf-badge-dot {
          width: 7px;
          height: 7px;
          border-radius: 9999px;
          background: #f87171;
          box-shadow: 0 0 10px #f87171;
          animation: nf-pulse 1.6s ease-in-out infinite;
        }
        .nf-frame {
          width: min(92vw, 720px);
          border-radius: 20px;
          padding: 10px;
          background: linear-gradient(145deg, rgba(167,139,250,0.35), rgba(236,72,153,0.2));
          box-shadow: 0 25px 80px rgba(0,0,0,0.45);
        }
        .nf-art {
          display: block;
          width: 100%;
          max-height: min(62vh, 520px);
          object-fit: contain;
          border-radius: 14px;
          background: rgba(7, 4, 20, 0.65);
        }
        .nf-copy {
          max-width: 36rem;
          margin: 0;
          font-size: 15px;
          line-height: 1.55;
          color: #c4b5fd;
        }
        .nf-actions {
          display: flex;
          flex-wrap: wrap;
          gap: 10px;
          justify-content: center;
        }
        .nf-home-btn, .nf-admin-btn {
          padding: 10px 18px;
          border-radius: 12px;
          border: 1px solid rgba(167, 139, 250, 0.45);
          font-size: 13px;
          font-weight: 600;
          cursor: pointer;
        }
        .nf-home-btn {
          background: rgba(91, 33, 182, 0.55);
          color: #f5f3ff;
        }
        .nf-admin-btn {
          background: rgba(15, 23, 42, 0.55);
          color: #e9d5ff;
        }
        .nf-home-btn:hover { background: rgba(109, 40, 217, 0.75); }
        .nf-admin-btn:hover { background: rgba(30, 41, 59, 0.85); }
        @keyframes nf-pulse {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.55; transform: scale(0.85); }
        }
        @keyframes nf-scan {
          0% { background-position: 0% 0%; }
          100% { background-position: 0% 100%; }
        }
        @media (max-width: 640px) {
          .nf-art { max-height: min(50vh, 400px); }
        }
      `}</style>
    </div>
  );
}
