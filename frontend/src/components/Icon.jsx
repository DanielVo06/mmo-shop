const PATHS = {
  copy: "M9 9h10v11H9z M5 15V4h10",
  check: "M5 12.5l4.5 4.5L19 7.5",
  download: "M12 4v11m0 0l-4-4m4 4l4-4M5 20h14",
  search: "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14z M20 20l-4-4",
  plus: "M12 5v14M5 12h14",
  minus: "M5 12h14",
  close: "M6 6l12 12M18 6L6 18",
  wallet: "M4 7h16v12H4z M4 7l12-3v3 M15 13h3",
  bolt: "M13 3L5 14h6l-1 7 8-11h-6z",
  receipt: "M6 3h12v18l-3-2-3 2-3-2-3 2z M9 8h6 M9 12h6",
  logout: "M10 4H5v16h5 M15 8l4 4-4 4 M19 12H9",
  chevron: "M6 9l6 6 6-6",
};

export default function Icon({ name, className = "h-4 w-4" }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}
