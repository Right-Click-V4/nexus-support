function publicAsset(name: string): string {
  const base = import.meta.env.BASE_URL || '/';
  const root = base.endsWith('/') ? base : `${base}/`;
  return `${root}${name}`;
}

const CANDIDATES = [
  publicAsset('real404.jpg'),
  '/nexus-support/real404.jpg',
  publicAsset('404.jpg'),
  '/nexus-support/404.jpg',
];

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
      </div>

      <div className="nf-content">
        <div className="nf-badge">
          <span className="nf-badge-dot" />
          Error 404 · Page not found
        </div>

        <div className="nf-frame">
          <img
            src={CANDIDATES[0]}
            alt="404 — page not found"
            className="nf-art"
            onError={(e) => {
              const el = e.currentTarget;
              const i = Number(el.dataset.fb || '0');
              const next = CANDIDATES[i + 1];
              if (next) {
                el.dataset.fb = String(i + 1);
                el.src = next;
              }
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
          position: fixed; inset: 0; z-index: 50; overflow: hidden;
          color: #f5f3ff; background: #070414;
        }
        .nf-bg {
          position: absolute; inset: 0; pointer-events: none;
          background:
            radial-gradient(ellipse 80% 55% at 50% 110%, rgba(109, 40, 217, 0.45) 0%, transparent 60%),
            linear-gradient(180deg, #050210 0%, #12042c 48%, #080318 100%);
        }
        .nf-grid {
          position: absolute; inset: 0; opacity: 0.18;
          background-image:
            linear-gradient(rgba(167, 139, 250, 0.12) 1px, transparent 1px),
            linear-gradient(90deg, rgba(167, 139, 250, 0.12) 1px, transparent 1px);
          background-size: 48px 48px;
        }
        .nf-orb { position: absolute; border-radius: 9999px; filter: blur(40px); opacity: 0.55; }
        .nf-orb-a { width: 280px; height: 280px; left: -60px; top: 10%; background: #7c3aed; }
        .nf-orb-b { width: 220px; height: 220px; right: -40px; top: 20%; background: #db2777; }
        .nf-orb-c { width: 180px; height: 180px; left: 40%; bottom: -40px; background: #2563eb; }
        .nf-content {
          position: relative; z-index: 1; min-height: 100%;
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          padding: 32px 20px 48px; text-align: center; gap: 16px;
        }
        .nf-badge {
          display: inline-flex; align-items: center; gap: 8px;
          padding: 6px 12px; border-radius: 9999px; font-size: 11px;
          letter-spacing: 0.08em; text-transform: uppercase; color: #ddd6fe;
          background: rgba(76, 29, 149, 0.45); border: 1px solid rgba(167, 139, 250, 0.35);
        }
        .nf-badge-dot {
          width: 7px; height: 7px; border-radius: 9999px; background: #f87171;
          box-shadow: 0 0 10px #f87171;
        }
        .nf-frame {
          width: min(92vw, 720px); border-radius: 20px; padding: 10px;
          background: linear-gradient(145deg, rgba(167,139,250,0.35), rgba(236,72,153,0.2));
          box-shadow: 0 25px 80px rgba(0,0,0,0.45);
        }
        .nf-art {
          display: block; width: 100%; max-height: min(62vh, 520px);
          object-fit: contain; border-radius: 14px; background: rgba(7, 4, 20, 0.65);
        }
        .nf-copy { max-width: 36rem; margin: 0; font-size: 15px; line-height: 1.55; color: #c4b5fd; }
        .nf-actions { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }
        .nf-home-btn, .nf-admin-btn {
          padding: 10px 18px; border-radius: 12px;
          border: 1px solid rgba(167, 139, 250, 0.45);
          font-size: 13px; font-weight: 600; cursor: pointer;
        }
        .nf-home-btn { background: rgba(91, 33, 182, 0.55); color: #f5f3ff; }
        .nf-admin-btn { background: rgba(15, 23, 42, 0.55); color: #e9d5ff; }
      `}</style>
    </div>
  );
}
