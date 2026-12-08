/** Íconos de línea (24×24, trazo 1.8) dibujados para la app: sin librerías. */
import type { ReactNode } from "react";

const I = ({ children }: { children: ReactNode }) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);

export const IconHome = () => (
  <I>
    <path d="M4 10.5 12 4l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5.5h-5V20H5a1 1 0 0 1-1-1z" />
  </I>
);
export const IconCalendar = () => (
  <I>
    <rect x="3.5" y="5" width="17" height="15" rx="2.5" />
    <path d="M3.5 9.5h17M8 3v4M16 3v4M8 13.5h3M8 16.5h6" />
  </I>
);
export const IconCard = () => (
  <I>
    <rect x="3" y="5.5" width="18" height="13" rx="2.5" />
    <path d="M3 10h18M7 15h3" />
  </I>
);
export const IconRepeat = () => (
  <I>
    <path d="M4 11V9.5A3.5 3.5 0 0 1 7.5 6H19l-3-3M20 13v1.5a3.5 3.5 0 0 1-3.5 3.5H5l3 3" />
  </I>
);
export const IconDebt = () => (
  <I>
    <path d="M12 3v18M7 7.5h7.5a3 3 0 0 1 0 6h-5a3 3 0 0 0 0 6H17" />
  </I>
);
export const IconList = () => (
  <I>
    <path d="M9 6h11M9 12h11M9 18h11" />
    <circle cx="4.5" cy="6" r="1" />
    <circle cx="4.5" cy="12" r="1" />
    <circle cx="4.5" cy="18" r="1" />
  </I>
);
export const IconLogout = () => (
  <I>
    <path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4M10 16l-4-4 4-4M6 12h10" />
  </I>
);
export const IconIncome = () => (
  <I>
    <path d="M12 19V5M6 11l6-6 6 6" />
  </I>
);
export const IconWallet = () => (
  <I>
    <path d="M4 7.5A2.5 2.5 0 0 1 6.5 5H18v3.5" />
    <rect x="4" y="8" width="16" height="11" rx="2.5" />
    <path d="M16 13.5h.01" />
  </I>
);
export const IconClock = () => (
  <I>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 7.5V12l3 2" />
  </I>
);
export const IconArrow = () => (
  <I>
    <path d="M5 12h14M13 6l6 6-6 6" />
  </I>
);
