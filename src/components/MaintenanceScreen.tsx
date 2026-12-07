import { DEFAULT_BRANDING } from '../lib/branding';

function publicAsset(name: string): string {
  const base = import.meta.env.BASE_URL || '/';
  const root = base.endsWith('/') ? base : `${base}/`;
  return `${root}${name}`;
}

const PRIMARY = publicAsset('realMaintenance.jpg');
const FALLBACKS = [
  publicAsset('realMaintenance.jpg'),
  publicAsset('maintenance.jpg'),
  '/nexus-support/realMaintenance.jpg',
];

function readMessage(): string {
  try {
    const cached = localStorage.getItem('nexus-branding-v1');
    if (cached) {
      const j = JSON.parse(cached) as { maintenanceMessage?: string };
      if (j.maintenanceMessage?.trim()) return j.maintenanceMessage.trim();
    }
  } catch {
    /* ignore */
  }
  return DEFAULT_BRANDING.maintenanceMessage;
}

export default function MaintenanceScreen({
  onAdminSignIn,
}: {
  onAdminSignIn?: () => void;
}) {
  const message = readMessage();

  return (
    <div className="maint-shell">
      <div className="maint-bg" aria-hidden>
        <div className="maint-grid" />
        <div className="maint-orb maint-orb-a" />
        <div className="maint-orb maint-orb-b" />
        <div className="maint-orb maint-orb-c" />
      </div>

      <div className="maint-content">
        <div className="maint-badge">
          <span className="maint-badge-dot" />
          System status · Maintenance
        </div>

        <div className="maint-frame">
          <img
            src={PRIMARY}
            alt={message}
            className="maint-art"
            onError={(e) => {
              const el = e.currentTarget;
              const i = Number(el.dataset.fb || '0');
              const next = FALLBACKS[i + 1];
              if (next) {
                el.dataset.fb = String(i + 1);
                el.src = next;
              }
            }}
          />
        </div>

        <p className="maint-copy">{message}</p>

        {onAdminSignIn ? (
          <button type="button" onClick={onAdminSignIn} className="maint-admin-btn">
            Admin sign in
          </button>
        ) : null}
      </div>

      <style>{`
        .maint-shell {
          position: fixed; inset: 0; z-index: 50; overflow: hidden;
          color: #f5f3ff; background: #070414;
        }
        .maint-bg {
          position: absolute; inset: 0; pointer-events: none;
          background:
            radial-gradient(ellipse 80% 55% at 50% 110%, rgba(109, 40, 217, 0.45) 0%, transparent 60%),
            linear-gradient(180deg, #050210 0%, #12042c 48%, #080318 100%);
        }
        .maint-grid {
          position: absolute; inset: 0; opacity: 0.18;
          background-image:
            linear-gradient(rgba(167, 139, 250, 0.12) 1px, transparent 1px),
            linear-gradient(90deg, rgba(167, 139, 250, 0.12) 1px, transparent 1px);
          background-size: 48px 48px;
        }
        .maint-orb { position: absolute; border-radius: 9999px; filter: blur(40px); opacity: 0.55; }
        .maint-orb-a { width: 280px; height: 280px; left: -60px; top: 10%; background: #7c3aed; }
        .maint-orb-b { width: 220px; height: 220px; right: -40px; top: 20%; background: #db2777; }
        .maint-orb-c { width: 180px; height: 180px; left: 40%; bottom: -40px; background: #2563eb; }
        .maint-content {
          position: relative; z-index: 1; min-height: 100%;
          display: flex; flex-direction: column; align-items: center; justify-content: center;
          padding: 32px 20px 48px; text-align: center; gap: 16px;
        }
        .maint-badge {
          display: inline-flex; align-items: center; gap: 8px;
          padding: 6px 12px; border-radius: 9999px; font-size: 11px;
          letter-spacing: 0.08em; text-transform: uppercase; color: #ddd6fe;
          background: rgba(76, 29, 149, 0.45); border: 1px solid rgba(167, 139, 250, 0.35);
        }
        .maint-badge-dot {
          width: 7px; height: 7px; border-radius: 9999px; background: #fbbf24;
          box-shadow: 0 0 10px #fbbf24;
        }
        .maint-frame {
          width: min(92vw, 720px); border-radius: 20px; padding: 10px;
          background: linear-gradient(145deg, rgba(167,139,250,0.35), rgba(236,72,153,0.2));
          box-shadow: 0 25px 80px rgba(0,0,0,0.45);
        }
        .maint-art {
          display: block; width: 100%; max-height: min(62vh, 520px);
          object-fit: contain; border-radius: 14px; background: rgba(7, 4, 20, 0.65);
        }
        .maint-copy { max-width: 36rem; margin: 0; font-size: 15px; line-height: 1.55; color: #c4b5fd; }
        .maint-admin-btn {
          margin-top: 4px; padding: 10px 18px; border-radius: 12px;
          border: 1px solid rgba(167, 139, 250, 0.45);
          background: rgba(91, 33, 182, 0.55); color: #f5f3ff;
          font-size: 13px; font-weight: 600; cursor: pointer;
        }
      `}</style>
    </div>
  );
}
