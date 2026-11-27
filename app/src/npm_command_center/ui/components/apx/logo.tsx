import { Link } from "@tanstack/react-router";

function Logo() {
  return (
    <Link to="/cockpit" className="flex items-center gap-2">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden>
        <rect width="32" height="32" rx="7" fill="#1B3139" />
        <path d="M5 24 L12.5 11 L17 18 L20 13.5 L27 24 Z" fill="#FF3621" />
        <path d="M12.5 11 L14.8 14.8 L12.5 13.6 L10.3 14.8 Z" fill="#fff" />
      </svg>
      <div className="leading-tight">
        <div className="text-sm font-bold">NorthPeak Media+</div>
        <div className="text-[11px] text-muted-foreground">Funnel Command Center</div>
      </div>
    </Link>
  );
}
export default Logo;
